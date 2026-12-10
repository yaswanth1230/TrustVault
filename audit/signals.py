from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out
)

from django.dispatch import receiver

from .utils import log_activity


@receiver(user_logged_in)
def record_login(sender, request, user, **kwargs):

    log_activity(
        request=request,
        user=user,
        action='login',
        description='User logged in successfully.'
    )


@receiver(user_logged_out)
def record_logout(sender, request, user, **kwargs):

    if user is not None:

        log_activity(
            request=request,
            user=user,
            action='logout',
            description='User logged out successfully.'
        )