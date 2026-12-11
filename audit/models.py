import hashlib
import hmac
import json

from django.conf import settings
from django.db import models, transaction, connection
from django.utils import timezone


GENESIS_HASH = '0' * 64


def calculate_hash(entry, key=None):
    payload = json.dumps(
        {
            'user_id': entry.user_id,
            'document_id': str(entry.document_id),
            'action': entry.action,
            'description': entry.description,
            'ip_address': entry.ip_address,
            'timestamp': entry.timestamp.isoformat(),
            'previous_hash': entry.previous_hash,
        },
        sort_keys=True,
        separators=(',', ':')
    )

    return hmac.new(
        (key or settings.AUDIT_HMAC_KEY).encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()


class AuditLog(models.Model):

    ACTION_CHOICES = [
        ('login', 'User Login'),
        ('logout', 'User Logout'),
        ('upload', 'Document Uploaded'),
        ('view', 'Document Viewed'),
        ('download', 'Document Downloaded'),
        ('share', 'Document Shared'),
        ('permission_change', 'Permission Changed'),
        ('revoke', 'Access Revoked'),
        ('delete', 'Document Deleted'),
        ('access_denied', 'Unauthorized Access'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='audit_logs'
    )

    document = models.ForeignKey(
        'documents.Document',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='audit_logs'
    )

    action = models.CharField(
        max_length=30,
        choices=ACTION_CHOICES
    )

    description = models.TextField(blank=True)

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True
    )

    timestamp = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        editable=False
    )

    previous_hash = models.CharField(
        max_length=64,
        default=GENESIS_HASH,
        editable=False
    )

    entry_hash = models.CharField(
        max_length=64,
        default='',
        editable=False
    )

    class Meta:
        ordering = ['-timestamp']

    def save(self, *args, **kwargs):

        if not self._state.adding:
            raise PermissionError(
                'Audit records cannot be modified.'
            )

        with transaction.atomic():

            if connection.vendor == "postgresql":
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT pg_advisory_xact_lock(%s)",
                        [82736401]
                    )


            previous = AuditLog.objects.order_by(
                '-id'
            ).first()

            self.previous_hash = (
                previous.entry_hash
                if previous else GENESIS_HASH
            )

            self.entry_hash = calculate_hash(self)

            return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):

        raise PermissionError(
            'Audit records cannot be deleted.'
        )

    def __str__(self):

        return (
            f"{self.user} - "
            f"{self.action} - "
            f"{self.timestamp}"
        )