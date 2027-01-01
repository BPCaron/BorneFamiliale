from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from calendars.exceptions import (
    CalendarAccountAlreadyLinkedError,
    CalendarAccountEmailConflictError,
)
from calendars.models import (
    CalendarAccount,
    CalendarCredential,
    CalendarCredentialName,
    CalendarProvider,
)
from calendars.services.accounts import connect_google_account

User = get_user_model()


class GoogleAccountServiceTests(TestCase):
    def connect_account(self):
        return connect_google_account(
            user=self.user,
            account_data=self.account_data,
            refresh_token=self.refresh_token,
        )

    def setUp(self):
        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "user1@example.com"},
            password="test-password-123",
        )

        self.other_user = User.objects.create_user(
            **{User.USERNAME_FIELD: "user2@example.com"},
            password="test-password-123",
        )

        self.account_data = {
            "remote_account_id": "123456789",
            "email": "google@example.com",
        }

        self.refresh_token = "fake-refresh-token"

    def test_create_google_account(self):
        account = self.connect_account()

        self.assertEqual(CalendarAccount.objects.count(), 1)

        self.assertEqual(account.user, self.user)
        self.assertEqual(account.provider, CalendarProvider.GOOGLE)
        self.assertEqual(
            account.remote_account_id,
            self.account_data["remote_account_id"],
        )
        self.assertEqual(account.email, self.account_data["email"])
        self.assertTrue(account.is_active)
        self.assertIsNone(account.last_sync)

    def test_google_refresh_token_is_encrypted(self):
        account = self.connect_account()

        credential = account.credentials.get(name=CalendarCredentialName.REFRESH_TOKEN)

        self.assertNotEqual(
            credential.encrypted_value,
            self.refresh_token,
        )

        self.assertEqual(
            account.get_credential(CalendarCredentialName.REFRESH_TOKEN),
            self.refresh_token,
        )

    def test_reconnect_google_account_without_duplicate(self):
        first_account = self.connect_account()
        second_account = self.connect_account()

        self.assertEqual(first_account.pk, second_account.pk)
        self.assertEqual(CalendarAccount.objects.count(), 1)
        self.assertEqual(second_account.credentials.count(), 1)

    def test_reconnect_google_account_updates_refresh_token(self):
        account = self.connect_account()

        self.refresh_token = "new-fake-refresh-token"

        self.connect_account()

        account.refresh_from_db()

        self.assertEqual(
            account.get_credential(CalendarCredentialName.REFRESH_TOKEN),
            "new-fake-refresh-token",
        )

        self.assertEqual(account.credentials.count(), 1)

    def test_reconnect_google_account_updates_email(self):
        account = self.connect_account()

        self.account_data["email"] = "new-google@example.com"

        self.connect_account()

        account.refresh_from_db()

        self.assertEqual(account.email, "new-google@example.com")
        self.assertEqual(CalendarAccount.objects.count(), 1)

    def test_reconnect_google_account_reactivates_account(self):
        account = self.connect_account()

        account.is_active = False
        account.save(update_fields=["is_active"])

        self.connect_account()

        account.refresh_from_db()

        self.assertTrue(account.is_active)
        self.assertEqual(CalendarAccount.objects.count(), 1)

    def test_google_account_already_linked_to_another_user(self):
        account = self.connect_account()

        with self.assertRaises(CalendarAccountAlreadyLinkedError):
            connect_google_account(
                user=self.other_user,
                account_data=self.account_data,
                refresh_token="another-refresh-token",
            )

        account.refresh_from_db()

        self.assertEqual(account.user, self.user)
        self.assertEqual(CalendarAccount.objects.count(), 1)

        self.assertEqual(
            account.get_credential(CalendarCredentialName.REFRESH_TOKEN),
            self.refresh_token,
        )

    def test_google_account_without_refresh_token(self):
        self.refresh_token = ""

        with self.assertRaises(ValueError):
            self.connect_account()

        self.assertEqual(CalendarAccount.objects.count(), 0)

    def test_google_account_with_incomplete_data(self):
        for field in ["remote_account_id", "email"]:
            with self.subTest(field=field):
                account_data = self.account_data.copy()
                account_data[field] = ""

                with self.assertRaises(ValueError):
                    connect_google_account(
                        user=self.user,
                        account_data=account_data,
                        refresh_token=self.refresh_token,
                    )

                self.assertEqual(CalendarAccount.objects.count(), 0)

    def test_google_account_rollback_on_encryption_failure(self):
        with patch(
            "calendars.models.encrypt",
            side_effect=RuntimeError("Erreur de chiffrement simulée"),
        ) as mock_encrypt:
            with self.assertRaises(RuntimeError):
                self.connect_account()

            mock_encrypt.assert_called_once_with(self.refresh_token)

        self.assertEqual(CalendarAccount.objects.count(), 0)
        self.assertEqual(CalendarCredential.objects.count(), 0)

    def test_google_account_email_conflict(self):
        account = self.connect_account()

        conflicting_data = self.account_data.copy()
        conflicting_data["remote_account_id"] = "987654321"

        with self.assertRaises(CalendarAccountEmailConflictError):
            connect_google_account(
                user=self.user,
                account_data=conflicting_data,
                refresh_token="another-refresh-token",
            )

        account.refresh_from_db()

        self.assertEqual(CalendarAccount.objects.count(), 1)

        self.assertEqual(
            account.remote_account_id,
            self.account_data["remote_account_id"],
        )

        self.assertEqual(
            account.get_credential(CalendarCredentialName.REFRESH_TOKEN),
            self.refresh_token,
        )
