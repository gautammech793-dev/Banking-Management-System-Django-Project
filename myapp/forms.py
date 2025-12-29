from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Transaction

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

class DepositForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ['amount']

class WithdrawForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ['amount']

class TransferForm(forms.Form):
    recipient_account = forms.CharField(max_length=5, label="Recipient Account Number")
    amount = forms.DecimalField(max_digits=12, decimal_places=2)