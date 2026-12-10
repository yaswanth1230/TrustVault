from ipaddress import ip_address

from .models import AuditLog


def get_client_ip(request):

    raw_ip = request.META.get('REMOTE_ADDR')

    if not raw_ip:
        return None

    try:
        return str(ip_address(raw_ip))
    except ValueError:
        return None


def log_activity(
    request,
    action,
    document=None,
    description=''
):

    user = request.user

    if not user.is_authenticated:
        user = None

    return AuditLog.objects.create(
        user=user,
        document=document,
        action=action,
        description=description,
        ip_address=get_client_ip(request)
    )