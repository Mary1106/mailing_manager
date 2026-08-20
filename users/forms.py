from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm

User = get_user_model()


class CustomUserCreationForm(forms.ModelForm):
    email = forms.EmailField(label="Электронная почта")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)
    password_confirm = forms.CharField(label="Повторите пароль", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ('email',)

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password_confirm and password != password_confirm:
            self.add_error('password_confirm', "Пароли не совпадают!")

        return cleaned_data

    # Переопределяем метод save, чтобы пароль зашифровался (хэшировался) при сохранении
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])  # Хэшируем!
        if commit:
            user.save()
        return user


class CustomAuthenticationForm(AuthenticationForm):
    # Переопределяем поле username, чтобы визуально оно стало Email-полем
    username = forms.EmailField(
        label="Электронная почта",
        widget=forms.EmailInput(attrs={
            'autofocus': True,
            'placeholder': 'example@mail.com'
        })
    )


class BanUserForm(forms.Form):
    reason = forms.CharField(
        label='Причина блокировки',
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Укажите причину бана...'})
    )


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = get_user_model()
        fields = ('first_name', 'last_name', 'avatar', 'country', 'city', 'comment')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'
