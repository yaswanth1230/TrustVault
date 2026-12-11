import hmac
from django.conf import settings

from django.core.management.base import BaseCommand, CommandError
from audit.models import AuditLog, calculate_hash, GENESIS_HASH


class Command(BaseCommand):

    help = "Verify the integrity of the audit hash chain."

    def handle(self, *args, **options):

        previous_hash = GENESIS_HASH
        count = 0

        for entry in AuditLog.objects.order_by("id").iterator():

            if entry.previous_hash != previous_hash:
                raise CommandError(
                    f"Broken audit chain at record {entry.id}"
                )

            key = settings.AUDIT_HMAC_KEY

            if entry.id <= settings.AUDIT_LEGACY_MAX_ID:
                key = settings.AUDIT_LEGACY_HMAC_KEY

                if not key:
                    raise CommandError(
                        "Legacy audit verification key missing."
                    )

            expected_hash = calculate_hash(entry, key=key)

            if not hmac.compare_digest(
                entry.entry_hash,
                expected_hash
            ):
                raise CommandError(
                    f"Audit tampering detected at record {entry.id}"
                )

            previous_hash = entry.entry_hash
            count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"PASS: All {count} audit records verified."
            )
        )
