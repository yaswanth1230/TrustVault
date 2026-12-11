from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import DatabaseError, transaction
from django.test import TestCase, override_settings

from audit.models import AuditLog, GENESIS_HASH


@override_settings(
    AUDIT_LEGACY_MAX_ID=0,
    AUDIT_LEGACY_HMAC_KEY=""
)
class AuditIntegrityTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="audit_test_user",
            password="TestPassword123!"
        )

        self.entry = AuditLog.objects.create(
            user=self.user,
            action="login",
            description="Test audit event"
        )

    def test_hash_generated(self):
        self.assertEqual(len(self.entry.entry_hash), 64)

    def test_genesis_hash(self):
        self.assertEqual(
            self.entry.previous_hash,
            GENESIS_HASH
        )

    def test_chain_link(self):
        second = AuditLog.objects.create(
            user=self.user,
            action="logout"
        )

        self.assertEqual(
            second.previous_hash,
            self.entry.entry_hash
        )

    def test_model_update_blocked(self):
        self.entry.description = "Tampered"

        with self.assertRaises(PermissionError):
            self.entry.save()

    def test_model_delete_blocked(self):
        with self.assertRaises(PermissionError):
            self.entry.delete()

    def test_database_update_blocked(self):
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                AuditLog.objects.filter(
                    pk=self.entry.pk
                ).update(description="Tampered")

    def test_database_delete_blocked(self):
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                AuditLog.objects.filter(
                    pk=self.entry.pk
                ).delete()

    def test_integrity_verification(self):
        output = StringIO()

        call_command("verify_audit", stdout=output)

        self.assertIn("PASS", output.getvalue())

    def test_login_audit_created_once(self):
        before = AuditLog.objects.filter(
            user=self.user,
            action="login"
        ).count()

        self.client.force_login(self.user)

        after = AuditLog.objects.filter(
            user=self.user,
            action="login"
        ).count()

        self.assertEqual(after, before + 1)
