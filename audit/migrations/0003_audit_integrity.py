import hashlib
import hmac
import json

from django.conf import settings
from django.db import migrations


def backfill_hashes(apps, schema_editor):
    AuditLog = apps.get_model("audit", "AuditLog")
    database = schema_editor.connection.alias
    previous_hash = "0" * 64

    for entry in AuditLog.objects.using(database).order_by("id"):
        payload = json.dumps(
            {
                "user_id": entry.user_id,
                "document_id": str(entry.document_id),
                "action": entry.action,
                "description": entry.description,
                "ip_address": entry.ip_address,
                "timestamp": entry.timestamp.isoformat(),
                "previous_hash": previous_hash,
            },
            sort_keys=True,
            separators=(",", ":")
        )

        entry_hash = hmac.new(
            settings.SECRET_KEY.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()

        AuditLog.objects.using(database).filter(
            pk=entry.pk
        ).update(
            previous_hash=previous_hash,
            entry_hash=entry_hash
        )

        previous_hash = entry_hash


class Migration(migrations.Migration):

    dependencies = [
        (
            "audit",
            "0002_auditlog_entry_hash_auditlog_previous_hash_and_more"
        ),
    ]

    operations = [
        migrations.RunPython(
            backfill_hashes,
            migrations.RunPython.noop
        ),
    ]
