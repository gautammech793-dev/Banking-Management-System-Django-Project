from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from .models import Account, Transaction
from .forms import RegisterForm, DepositForm, WithdrawForm, TransferForm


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
    account = Account.objects.get(user=request.user)
    transactions = Transaction.objects.filter(account=account).order_by('-timestamp')[:5]  # last 5 transactions
    return render(request, 'dashboard.html', {
        'account': account,
        'transactions': transactions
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
            recipient_username = form.cleaned_data['recipient']
            amount = form.cleaned_data['amount']
            try:
                recipient_user = User.objects.get(username=recipient_username)
                recipient_account = Account.objects.get(user=recipient_user)

                if account.balance >= amount:
                    # Deduct from sender
                    account.balance -= amount
                    account.save()

                    # Credit recipient
                    recipient_account.balance += amount
                    recipient_account.save()

                    # Save transactions
                    Transaction.objects.create(
                        account=account,
                        transaction_type='transfer',
                        amount=amount,
                        note=f"To {recipient_username}"
                    )
                    Transaction.objects.create(
                        account=recipient_account,
                        transaction_type='transfer',
                        amount=amount,
                        note=f"From {account.user.username}"
                    )

                    messages.success(request, f"Successfully transferred ₹{amount} to {recipient_username}")
                    return redirect('dashboard')
                else:
                    messages.error(request, "Insufficient balance for transfer")
            except User.DoesNotExist:
                form.add_error('recipient', 'Recipient not found')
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