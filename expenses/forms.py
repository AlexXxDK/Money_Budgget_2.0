from django import forms
from .models import Expense, Category
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth import get_user_model

User = get_user_model()

class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['amount', 'category', 'date']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }
        labels = {
            'amount': 'Сумма',
            'category': 'Категория',
            'date': 'Дата',
        }

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите название категории'
            })
        }
        labels = {
            'name': 'Название категории',
        }

class RegisterForm(UserCreationForm):
    username = forms.CharField(
        label='Имя пользователя',
        help_text='Обязательное поле. Не более 150 символов. Только буквы, цифры и символы @/./+/-/_'
    )
    email = forms.EmailField(
        label='Электронная почта',
        help_text='Укажите действующий адрес электронной почты.'
    )
    password1 = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput,
        help_text='Пароль должен содержать не менее 8 символов и не быть слишком простым.'
    )
    password2 = forms.CharField(
        label='Подтверждение пароля',
        widget=forms.PasswordInput,
        help_text='Введите тот же пароль ещё раз для подтверждения.'
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Имя пользователя'
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput
    )


from django import forms
from .models import Family


class FamilyForm(forms.ModelForm):
    class Meta:
        model = Family
        fields = ['name']


class AddMemberForm(forms.Form):
    email = forms.EmailField(label='Email пользователя')