from unittest.mock import patch
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model

from .models import EmailChallenge, VerifiedEmail
from .services import issue_otp, verify_otp
from documents.forms import DocumentShareForm


User = get_user_model()


class OTPSecurityTests(TestCase):

    def setUp(self):
        self.email = "test@example.com"
        self.session = "session-test"
        self.account = "account-test"

        with patch(
            "accounts.services.send_otp_email",
            return_value=True
        ), patch(
            "accounts.services.generate_otp",
            return_value="123456"
        ):
            success, _ = issue_otp(
                self.email, "signup",
                self.session, self.account
            )
            self.assertTrue(success)

    def verify(self, otp="123456", session=None,
               account=None, purpose="signup"):
        return verify_otp(
            self.email, purpose, otp,
            session or self.session,
            account or self.account
        )[0]

    def test_correct_otp(self):
        self.assertTrue(self.verify())

    def test_wrong_otp(self):
        self.assertFalse(self.verify("999999"))

    def test_otp_replay_blocked(self):
        self.assertTrue(self.verify())
        self.assertFalse(self.verify())

    def test_wrong_session_blocked(self):
        self.assertFalse(
            self.verify(session="other-session")
        )

    def test_wrong_account_blocked(self):
        self.assertFalse(
            self.verify(account="other-account")
        )

    def test_wrong_purpose_blocked(self):
        self.assertFalse(
            self.verify(purpose="reset")
        )

    def test_expired_otp_blocked(self):
        EmailChallenge.objects.filter(
            email=self.email
        ).update(
            expires_at=timezone.now() - timedelta(seconds=1)
        )
        self.assertFalse(self.verify())

    def test_attempt_limit(self):
        for _ in range(5):
            self.assertFalse(self.verify("999999"))

        self.assertFalse(self.verify())

    def test_resend_cooldown(self):
        success, _ = issue_otp(
            self.email, "signup",
            self.session, self.account
        )
        self.assertFalse(success)

    def test_otp_not_stored_plaintext(self):
        challenge = EmailChallenge.objects.get(
            email=self.email
        )
        self.assertNotEqual(challenge.otp_hash, "123456")


class EmailAccessTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            password="TestPassword123!"
        )

        self.recipient = User.objects.create_user(
            username="recipient",
            password="TestPassword123!"
        )

        VerifiedEmail.objects.create(
            user=self.recipient,
            email="recipient@example.com"
        )

    def test_verified_email_login(self):
        response = self.client.post("/login/", {
            "username": "recipient@example.com",
            "password": "TestPassword123!"
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.client.session.get("_auth_user_id"),
            str(self.recipient.pk)
        )

    def test_share_verified_email(self):
        form = DocumentShareForm(
            data={
                "username": "RECIPIENT@example.com",
                "permission": "view"
            },
            owner=self.owner
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            form.cleaned_data["username"],
            self.recipient
        )

    def test_unknown_email_rejected(self):
        form = DocumentShareForm(
            data={
                "username": "unknown@example.com",
                "permission": "view"
            },
            owner=self.owner
        )
        self.assertFalse(form.is_valid())

    def test_unverified_email_rejected(self):
        self.recipient.email = "unverified@example.com"
        self.recipient.save()

        form = DocumentShareForm(
            data={
                "username": "unverified@example.com",
                "permission": "view"
            },
            owner=self.owner
        )
        self.assertFalse(form.is_valid())

    def test_reset_without_otp_blocked(self):
        response = self.client.get("/reset-password/")
        self.assertRedirects(
            response, "/forgot-password/"
        )
