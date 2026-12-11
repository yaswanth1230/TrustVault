from django.conf import settings
from django.db import models


class VerifiedEmail(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='verified_email'
    )

    email = models.EmailField(unique=True)
    verified_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


class EmailChallenge(models.Model):

    PURPOSE_CHOICES = [
        ('signup', 'Signup Verification'),
        ('reset', 'Password Reset'),
        ('link', 'Existing Account Verification'),
    ]

    email = models.EmailField()
    purpose = models.CharField(
        max_length=10,
        choices=PURPOSE_CHOICES
    )

    otp_hash = models.CharField(max_length=256)

    session_binding = models.CharField(
        max_length=64,
        default='',
        editable=False
    )

    account_binding = models.CharField(
        max_length=64,
        default='',
        editable=False
    )

    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveIntegerField(default=0)
    consumed = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['email', 'purpose'],
                name='unique_email_challenge'
            )
        ]

    def __str__(self):
        return f'{self.purpose} verification'


class AuthenticationRateLimit(models.Model):
    scope = models.CharField(max_length=50)
    identifier = models.CharField(max_length=64)
    count = models.PositiveIntegerField(default=0)
    window_started_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['scope', 'identifier'],
                name='unique_auth_rate_limit'
            )
        ]
