from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from .models import Account, Transaction
from .forms import RegisterForm, DepositForm, WithdrawForm, TransferForm
from django.db.models import Sum
from django.db import transaction as db_transaction

# ------------------ PUBLIC VIEWS ------------------
def welcome(request):
    return render(request, 'welcome.html')


def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            Account.objects.create(user=user, balance=0.00)
            login(request, user)
            return redirect('dashboard')
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form': form})


def user_login(request):
    if request.method == "POST":
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password")
    return render(request, 'login.html')


def user_logout(request):
    logout(request)
    return redirect('welcome')


# ------------------ BANKING FEATURES ------------------

@login_required
def dashboard(request):
    account, created = Account.objects.get_or_create(
        user=request.user,
        defaults={"balance": 0}
    )

    transactions = (
        account.transactions
        .all()
        .order_by('-timestamp')[:5]
    )

    chart_data = (
        account.transactions
        .values('transaction_type')
        .annotate(total=Sum('amount'))
    )

    return render(request, 'dashboard.html', {
        'account': account,
        'transactions': transactions,
        'chart_data': chart_data
    })



@login_required
def deposit(request):
    account = Account.objects.get(user=request.user)
    if request.method == "POST":
        form = DepositForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data['amount']
            account.balance += amount
            account.save()
            Transaction.objects.create(
                account=account,
                transaction_type='deposit',
                amount=amount,
                note="Deposit"
            )
            messages.success(request, f"Successfully deposited ₹{amount}")
            return redirect('dashboard')
    else:
        form = DepositForm()
    return render(request, 'deposit.html', {'form': form})


@login_required
def withdraw(request):
    account = Account.objects.get(user=request.user)
    if request.method == "POST":
        form = WithdrawForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data['amount']
            if account.balance >= amount:
                account.balance -= amount
                account.save()
                Transaction.objects.create(
                    account=account,
                    transaction_type='withdraw',
                    amount=amount,
                    note="Withdrawal"
                )
                messages.success(request, f"Successfully withdrew ₹{amount}")
                return redirect('dashboard')
            else:
                messages.error(request, "Insufficient balance")
    else:
        form = WithdrawForm()
    return render(request, 'withdraw.html', {'form': form})


@login_required
def transfer(request):
    account = Account.objects.get(user=request.user)

    if request.method == "POST":
        form = TransferForm(request.POST)
        if form.is_valid():
            recipient_number = form.cleaned_data['recipient_account']
            amount = form.cleaned_data['amount']

            try:
                recipient_account = Account.objects.get(account_number=recipient_number)

                if account == recipient_account:
                    form.add_error('recipient_account', "Cannot transfer to your own account")
                elif account.balance >= amount:
                    with db_transaction.atomic():
                        # Deduct from sender
                        account.balance -= amount
                        account.save()

                        # Credit recipient
                        recipient_account.balance += amount
                        recipient_account.save()

                        # Create transactions
                        Transaction.objects.create(
                            account=account,
                            transaction_type='transfer',
                            amount=amount,
                            note=f"To {recipient_account.account_number}"
                        )
                        Transaction.objects.create(
                            account=recipient_account,
                            transaction_type='transfer',
                            amount=amount,
                            note=f"From {account.account_number}"
                        )

                        messages.success(request, f"₹{amount} transferred to {recipient_account.account_number}")
                        return redirect('dashboard')
                else:
                    messages.error(request, "Insufficient balance for transfer")

            except Account.DoesNotExist:
                form.add_error('recipient_account', 'Recipient account not found')

    else:
        form = TransferForm()

    return render(request, 'transfer.html', {'form': form})

@login_required
def transactions(request):
    account = Account.objects.get(user=request.user)
    transactions = Transaction.objects.filter(account=account).order_by('-timestamp')
    return render(request, 'transactions.html', {   # ✅ fixed path
        'account': account,
        'transactions': transactions
    })