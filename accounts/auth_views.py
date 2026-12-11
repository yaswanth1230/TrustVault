import secrets
import hashlib

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.db import transaction, IntegrityError
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import never_cache
from django.utils import timezone

from .forms import (
    SignupForm,
    OTPForm,
    ForgotPasswordForm,
    ResetPasswordForm,
)
from .models import VerifiedEmail
from .services import (
    issue_otp,
    verify_otp,
    rate_limit,
)

User = get_user_model()


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def session_binding(request):
    if not request.session.get('otp_session_token'):
        request.session['otp_session_token'] = (
            secrets.token_hex(32)
        )

    return digest(request.session['otp_session_token'])


def allow_request(request, scope, limit=20):
    ip = request.META.get('REMOTE_ADDR', 'unknown')
    return rate_limit(scope, ip, limit, 3600)


def auth_page(request, form, title, description,
              button, error=None, resend=False):

    return render(
        request,
        'accounts/verification.html',
        {
            'form': form,
            'heading': title,
            'description': description,
            'button': button,
            'error': error,
            'resend': resend,
        }
    )


@never_cache
@require_http_methods(["GET", "POST"])
def signup(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    form = SignupForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():

        if not allow_request(request, 'signup_ip'):
            form.add_error(None, 'Too many requests. Try again later.')
        else:
            email = form.cleaned_data['email']

            pending = {
                'username': form.cleaned_data['username'],
                'email': email,
                'password_hash': make_password(
                    form.cleaned_data['password1']
                ),
                'binding': secrets.token_hex(32),
            }

            success, message = issue_otp(
                email,
                'signup',
                session_binding(request),
                pending['binding'],
            )

            if success:
                request.session['pending_signup'] = pending
                return redirect('verify_signup')

            form.add_error(None, message)

    return render(
        request,
        'accounts/signup.html',
        {'form': form}
    )


@never_cache
@require_http_methods(["GET", "POST"])
def verify_signup(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    pending = request.session.get('pending_signup')

    if not pending:
        return redirect('signup')

    form = OTPForm(request.POST or None)
    error = None

    if request.method == 'POST':

        if not allow_request(request, 'signup_verify_ip', 40):
            error = 'Too many requests. Try again later.'

        elif request.POST.get('action') == 'resend':

            success, error = issue_otp(
                pending['email'],
                'signup',
                session_binding(request),
                pending['binding'],
            )

        elif form.is_valid():

            try:
                with transaction.atomic():

                    success, error = verify_otp(
                        pending['email'],
                        'signup',
                        form.cleaned_data['otp'],
                        session_binding(request),
                        pending['binding'],
                    )

                    if success:

                        if User.objects.filter(
                            username__iexact=pending['username']
                        ).exists():
                            raise IntegrityError('Username unavailable')

                        user = User.objects.create(
                            username=pending['username'],
                            email=pending['email'],
                            password=pending['password_hash'],
                            is_active=True,
                        )

                        VerifiedEmail.objects.create(
                            user=user,
                            email=pending['email'],
                        )

                if success:
                    request.session.pop('pending_signup', None)
                    request.session.cycle_key()
                    return redirect('login')

            except IntegrityError:
                request.session.pop('pending_signup', None)
                return redirect('signup')

    return auth_page(
        request,
        form,
        'Verify your email',
        'Enter the verification code sent to your email.',
        'Verify Email',
        error,
        resend=True,
    )


@never_cache
@require_http_methods(["GET", "POST"])
def forgot_password(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    form = ForgotPasswordForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():

        if not allow_request(request, 'password_reset_ip'):
            form.add_error(None, 'Too many requests. Try again later.')
        else:
            email = form.cleaned_data['email']

            verified = VerifiedEmail.objects.filter(
                email=email,
                user__is_active=True,
            ).select_related('user').first()

            pending = {
                'email': email,
                'binding': secrets.token_hex(32),
                'user_id': verified.user_id if verified else None,
                'password_binding': (
                    digest(verified.user.password)
                    if verified else None
                ),
            }

            request.session.pop('reset_authorization', None)
            request.session['pending_reset'] = pending

            if verified:
                issue_otp(
                    email,
                    'reset',
                    session_binding(request),
                    pending['binding'],
                )

            return redirect('verify_reset')

    return auth_page(
        request,
        form,
        'Forgot password?',
        'Enter your registered email address.',
        'Send Verification Code',
    )


@never_cache
@require_http_methods(["GET", "POST"])
def verify_reset(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    pending = request.session.get('pending_reset')

    if not pending:
        return redirect('forgot_password')

    form = OTPForm(request.POST or None)
    error = None

    if request.method == 'POST':

        if not allow_request(request, 'reset_verify_ip', 40):
            error = 'Too many requests. Try again later.'

        elif request.POST.get('action') == 'resend':

            if pending['user_id']:
                issue_otp(
                    pending['email'],
                    'reset',
                    session_binding(request),
                    pending['binding'],
                )

            error = 'If the account exists, a code may be sent.'

        elif form.is_valid():

            if pending['user_id']:

                success, message = verify_otp(
                    pending['email'],
                    'reset',
                    form.cleaned_data['otp'],
                    session_binding(request),
                    pending['binding'],
                )

                if success:

                    request.session['reset_authorization'] = {
                        'user_id': pending['user_id'],
                        'email': pending['email'],
                        'password_binding': pending['password_binding'],
                        'expires': int(timezone.now().timestamp()) + 300,
                    }

                    request.session.pop('pending_reset', None)
                    request.session.cycle_key()

                    return redirect('reset_password')

            error = 'Invalid or expired verification code.'

    return auth_page(
        request,
        form,
        'Verify your identity',
        'If your email is registered, enter the code sent to it.',
        'Verify Code',
        error,
        resend=True,
    )


@never_cache
@require_http_methods(["GET", "POST"])
def reset_password(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    authorization = request.session.get('reset_authorization')

    if not authorization:
        return redirect('forgot_password')

    if timezone.now().timestamp() >= authorization['expires']:
        request.session.pop('reset_authorization', None)
        return redirect('forgot_password')

    with transaction.atomic():

        user = User.objects.select_for_update().filter(
            pk=authorization['user_id'],
            is_active=True,
            verified_email__email=authorization['email'],
        ).first()

        if (
            not user
            or not secrets.compare_digest(
                digest(user.password),
                authorization['password_binding']
            )
        ):
            request.session.pop('reset_authorization', None)
            return redirect('forgot_password')

        form = ResetPasswordForm(user, request.POST or None)

        if request.method == 'POST' and form.is_valid():

            form.save()

            request.session.pop('reset_authorization', None)
            request.session.pop('pending_reset', None)
            request.session.cycle_key()

            return redirect('login')

    return auth_page(
        request,
        form,
        'Create a new password',
        'Choose a strong password for your account.',
        'Reset Password',
    )


from django.contrib.auth.decorators import login_required
from .forms import LinkEmailForm


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def account_settings(request):

    verified = VerifiedEmail.objects.filter(
        user=request.user
    ).first()

    form = LinkEmailForm(request.POST or None)

    if request.method == 'POST' and not verified:

        if not allow_request(request, 'link_email_ip'):
            form.add_error(None, 'Too many requests.')

        elif not request.user.check_password(
            request.POST.get('current_password', '')
        ):
            form.add_error(None, 'Incorrect current password.')

        elif form.is_valid():

            pending = {
                'email': form.cleaned_data['email'],
                'user_id': request.user.pk,
                'binding': secrets.token_hex(32),
                'password_binding': digest(request.user.password),
            }

            success, message = issue_otp(
                pending['email'],
                'link',
                session_binding(request),
                pending['binding'],
            )

            if success:
                request.session['pending_link'] = pending
                return redirect('verify_link_email')

            form.add_error(None, message)

    return render(
        request,
        'accounts/account_settings.html',
        {
            'verified': verified,
            'form': form,
        }
    )


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def verify_link_email(request):

    pending = request.session.get('pending_link')

    if (
        not pending
        or pending['user_id'] != request.user.pk
        or pending['password_binding'] != digest(request.user.password)
    ):
        request.session.pop('pending_link', None)
        return redirect('account_settings')

    form = OTPForm(request.POST or None)
    error = None

    if request.method == 'POST':

        if not allow_request(request, 'link_verify_ip', 40):
            error = 'Too many requests. Try again later.'

        elif request.POST.get('action') == 'resend':

            success, error = issue_otp(
                pending['email'],
                'link',
                session_binding(request),
                pending['binding'],
            )

        elif form.is_valid():

            try:
                with transaction.atomic():

                    user = User.objects.select_for_update().get(
                        pk=request.user.pk
                    )

                    if (
                        not user.is_active
                        or digest(user.password) != pending['password_binding']
                        or VerifiedEmail.objects.filter(user=user).exists()
                    ):
                        request.session.pop('pending_link', None)
                        return redirect('account_settings')

                    success, error = verify_otp(
                        pending['email'],
                        'link',
                        form.cleaned_data['otp'],
                        session_binding(request),
                        pending['binding'],
                    )

                    if success:

                        VerifiedEmail.objects.create(
                            user=user,
                            email=pending['email'],
                        )

                        user.email = pending['email']
                        user.save(update_fields=['email'])

                if success:
                    request.session.pop('pending_link', None)
                    return redirect('account_settings')

            except IntegrityError:
                error = 'This email is already registered.'

    return render(
        request,
        'accounts/link_verification.html',
        {
            'form': form,
            'error': error,
        }
    )
