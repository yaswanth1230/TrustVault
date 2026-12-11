from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    UserCreationForm,
    AuthenticationForm,
    SetPasswordForm,
)

from .models import VerifiedEmail
from .services import normalize_email


User = get_user_model()


class SignupForm(UserCreationForm):

    email = forms.EmailField(
        required=True,
        max_length=254,
        label="Email Address",
        widget=forms.EmailInput(attrs={
            'placeholder': 'Enter your email address',
            'autocomplete': 'email',
        })
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            'username',
            'email',
            'password1',
            'password2',
        )

    def clean_username(self):
        username = super().clean_username()

        if '@' in username:
            raise forms.ValidationError(
                "Username cannot contain @."
            )

        if User.objects.filter(
            username__iexact=username
        ).exists():
            raise forms.ValidationError(
                "This username is already taken."
            )

        return username

    def clean_email(self):
        email = normalize_email(
            self.cleaned_data['email']
        )

        if VerifiedEmail.objects.filter(
            email__iexact=email
        ).exists():
            raise forms.ValidationError(
                "This email is already registered."
            )

        return email


class EmailLoginForm(AuthenticationForm):

    username = forms.CharField(
        label="Username or Email",
        max_length=254,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter username or email',
            'autocomplete': 'username',
            'autofocus': True,
        })
    )

    def clean(self):
        identifier = self.cleaned_data.get(
            'username', ''
        ).strip()

        if '@' in identifier:

            verified = (
                VerifiedEmail.objects
                .select_related('user')
                .filter(
                    email=normalize_email(identifier),
                    user__is_active=True
                )
                .first()
            )

            if verified:
                legacy = User.objects.filter(
                    username=identifier
                ).exclude(pk=verified.user_id).exists()

                if legacy:
                    raise self.get_invalid_login_error()

                self.cleaned_data['username'] = (
                    verified.user.username
                )

        return super().clean()


class OTPForm(forms.Form):

    otp = forms.RegexField(
        regex=r'\A[0-9]{6}\Z',
        min_length=6,
        max_length=6,
        label="Verification Code",
        error_messages={
            'invalid': 'Enter a valid 6-digit code.'
        },
        widget=forms.TextInput(attrs={
            'placeholder': '000000',
            'autocomplete': 'one-time-code',
            'inputmode': 'numeric',
            'maxlength': '6',
        })
    )


class ForgotPasswordForm(forms.Form):

    email = forms.EmailField(
        max_length=254,
        label="Registered Email Address",
        widget=forms.EmailInput(attrs={
            'placeholder': 'Enter your registered email',
            'autocomplete': 'email',
        })
    )

    def clean_email(self):
        return normalize_email(
            self.cleaned_data['email']
        )


class ResetPasswordForm(SetPasswordForm):
    pass


class LinkEmailForm(forms.Form):

    email = forms.EmailField(
        max_length=254,
        label="Email Address",
        widget=forms.EmailInput(attrs={
            'placeholder': 'Enter your email address',
            'autocomplete': 'email',
        })
    )

    def clean_email(self):
        email = normalize_email(
            self.cleaned_data['email']
        )

        if VerifiedEmail.objects.filter(
            email__iexact=email
        ).exists():
            raise forms.ValidationError(
                "This email is already registered."
            )

        return email
