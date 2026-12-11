import os
import json
import secrets
import hashlib
import hmac
import logging
import urllib.request

from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.db import transaction
from django.utils import timezone

from .models import EmailChallenge, AuthenticationRateLimit


logger = logging.getLogger(__name__)

OTP_EXPIRY = 300
RESEND_COOLDOWN = 60
MAX_ATTEMPTS = 5


def normalize_email(email):
    return email.strip().lower()


def generate_otp():
    return f"{secrets.randbelow(1000000):06d}"


@transaction.atomic
def rate_limit(scope, identifier, limit, window_seconds):
    identifier = hashlib.sha256(
        str(identifier).encode()
    ).hexdigest()

    now = timezone.now()

    record, created = (
        AuthenticationRateLimit.objects
        .select_for_update()
        .get_or_create(
            scope=scope,
            identifier=identifier,
            defaults={
                'count': 0,
                'window_started_at': now
            }
        )
    )

    if now >= record.window_started_at + timedelta(
        seconds=window_seconds
    ):
        record.count = 0
        record.window_started_at = now

    if record.count >= limit:
        return False

    record.count += 1
    record.save(
        update_fields=['count', 'window_started_at']
    )

    return True


def send_email(email, subject, html_content):

    api_key = os.getenv('BREVO_API_KEY')
    sender = os.getenv('BREVO_SENDER_EMAIL')

    if not api_key or not sender:
        logger.error("Email service is not configured.")
        return False

    payload = {
        "sender": {
            "name": "TrustVault",
            "email": sender
        },
        "to": [{"email": email}],
        "subject": subject,
        "htmlContent": html_content
    }

    request = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode(),
        headers={
            "api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request, timeout=15
        ) as response:
            return response.status == 201

    except Exception:
        logger.warning("Email delivery request failed.")
        return False


def send_otp_email(email, otp, purpose):

    titles = {
        'signup': 'Verify your email',
        'reset': 'Reset your password',
        'link': 'Verify your email'
    }

    title = titles[purpose]

    html = f"""
    <div style="font-family:Arial;background:#f4f7fc;
                padding:30px;">
      <div style="max-width:480px;margin:auto;
                  background:white;padding:30px;
                  border-radius:14px;">

        <h2 style="color:#2563eb;">TrustVault</h2>

        <h2>{title}</h2>

        <p>Use the following verification code:</p>

        <div style="background:#eff6ff;padding:20px;
                    text-align:center;font-size:34px;
                    letter-spacing:8px;font-weight:bold;
                    color:#2563eb;">
            {otp}
        </div>

        <p>This code expires in 5 minutes.</p>

        <p>Never share this code with anyone.</p>

        <p>If you did not request this code,
           you can ignore this email.</p>

        <hr>

        <small>
          TrustVault | Secure Sharing. Controlled Access.
        </small>

      </div>
    </div>
    """

    return send_email(
        email,
        f"TrustVault - {title}",
        html
    )


def issue_otp(email, purpose, session_binding, account_binding):
    email = normalize_email(email)

    if not session_binding or not account_binding:
        return False, "Invalid verification request."

    if purpose not in ('signup', 'reset', 'link'):
        return False, "Invalid verification request."

    if not rate_limit(
        'otp_send_email', email, 5, 3600
    ):
        return False, "Too many requests. Try again later."

    if not rate_limit('otp_global', 'all', 200, 86400):
        return False, "Email service limit reached. Try again later."

    with transaction.atomic():

        now = timezone.now()

        challenge, created = (
            EmailChallenge.objects
            .select_for_update()
            .get_or_create(
                email=email,
                purpose=purpose,
                defaults={
                    'otp_hash': '',
                    'expires_at': now
                }
            )
        )

        if not created:
            if now < challenge.created_at + timedelta(
                seconds=RESEND_COOLDOWN
            ):
                return False, "Please wait 60 seconds before requesting another code."

        otp = generate_otp()

        challenge.session_binding = session_binding
        challenge.account_binding = account_binding
        challenge.otp_hash = make_password(
            hmac.new(
                settings.SECRET_KEY.encode(),
                otp.encode(),
                hashlib.sha256
            ).hexdigest()
        )
        challenge.created_at = now
        challenge.expires_at = now + timedelta(
            seconds=OTP_EXPIRY
        )
        challenge.attempts = 0
        challenge.consumed = False

        challenge.save()

    if not send_otp_email(email, otp, purpose):
        return False, "Unable to send email. Please try again later."

    return True, "Verification code sent successfully."


@transaction.atomic
def verify_otp(email, purpose, otp, session_binding, account_binding):

    email = normalize_email(email)
    otp = str(otp).strip()

    if len(otp) != 6 or not otp.isascii() or not otp.isdigit():
        return False, "Enter a valid 6-digit code."

    if not rate_limit(
        'otp_verify_email', email, 15, 3600
    ):
        return False, "Too many attempts. Try again later."

    challenge = (
        EmailChallenge.objects
        .select_for_update()
        .filter(email=email, purpose=purpose)
        .first()
    )

    if challenge is None or challenge.consumed:
        return False, "Invalid or already used code."

    if not session_binding or not account_binding:
        return False, "Invalid verification request."

    if not secrets.compare_digest(
        challenge.session_binding, session_binding
    ):
        return False, "Invalid verification session."

    if not secrets.compare_digest(
        challenge.account_binding, account_binding
    ):
        return False, "Invalid verification request."

    if timezone.now() >= challenge.expires_at:
        return False, "Code expired. Request a new code."

    if challenge.attempts >= MAX_ATTEMPTS:
        return False, "Maximum attempts reached. Request a new code."

    challenge.attempts += 1

    protected_otp = hmac.new(
        settings.SECRET_KEY.encode(),
        otp.encode(),
        hashlib.sha256
    ).hexdigest()

    if not check_password(protected_otp, challenge.otp_hash):

        challenge.save(update_fields=['attempts'])

        remaining = MAX_ATTEMPTS - challenge.attempts

        return False, f"Incorrect code. {remaining} attempts remaining."

    challenge.consumed = True

    challenge.save(
        update_fields=['attempts', 'consumed']
    )

    return True, "Email verified successfully."
