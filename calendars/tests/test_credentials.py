from datetime import timedelta

from cryptography.fernet import Fernet, InvalidToken
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone

from calendars.models import (
    CalendarAccount,
    CalendarCredential,
    CalendarCredentialName,
)

from .helpers import create_calendar_account

PASSWORD = CalendarCredentialName.PASSWORD
SECRET = "mot-de-passe-été"


@override_settings(
    CALENDAR_ENCRYPTION_KEY=Fernet.generate_key().decode()
)
class CalendarCredentialTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.account_1 = create_calendar_account(email="bruno@example.com")
        cls.account_2 = create_calendar_account(email="marie@example.com")

    def test_credential_roundtrip(self):
        self.account_1.set_credential(PASSWORD, SECRET)

        # Le compte est relu pour passer réellement par la base.
        account = CalendarAccount.objects.get(pk=self.account_1.pk)

        self.assertEqual(account.get_credential(PASSWORD), SECRET)

    def test_value_is_encrypted_in_database(self):
        self.account_1.set_credential(PASSWORD, SECRET)

        stored_value = CalendarCredential.objects.values_list(
            "encrypted_value", flat=True
        ).get()

        self.assertNotEqual(stored_value, "")
        self.assertNotIn(SECRET, stored_value)

    def test_set_credential_replaces_existing_value(self):
        self.account_1.set_credential(PASSWORD, "ancien")

        # update() contourne auto_now : la date est antidatée pour ne pas
        # dépendre de la résolution de l'horloge.
        self.account_1.credentials.update(
            updated_at=timezone.now() - timedelta(days=1)
        )
        credential = self.account_1.credentials.get()

        self.account_1.set_credential(PASSWORD, "nouveau")

        # get() échouerait si un doublon avait été créé.
        updated_credential = self.account_1.credentials.get()

        self.assertEqual(updated_credential.pk, credential.pk)
        self.assertGreater(
            updated_credential.updated_at, credential.updated_at
        )
        self.assertEqual(self.account_1.get_credential(PASSWORD), "nouveau")

    def test_accounts_have_separate_credentials(self):
        self.account_1.set_credential(PASSWORD, "secret-bruno")
        self.account_2.set_credential(PASSWORD, "secret-marie")

        self.assertEqual(
            self.account_1.get_credential(PASSWORD), "secret-bruno"
        )
        self.assertEqual(
            self.account_2.get_credential(PASSWORD), "secret-marie"
        )

    def test_missing_credential(self):
        # Le secret d'un autre compte ne doit jamais être utilisé.
        self.account_2.set_credential(PASSWORD, SECRET)

        with self.assertRaises(ValueError) as context:
            self.account_1.get_credential(PASSWORD)

        message = str(context.exception)
        self.assertIn(PASSWORD.value, message)
        self.assertIn(self.account_1.effective_name, message)
        self.assertNotIn(SECRET, message)

    def test_empty_value_is_rejected(self):
        self.account_1.set_credential(PASSWORD, SECRET)

        for value in ("", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.account_1.set_credential(PASSWORD, value)

        self.assertEqual(self.account_1.get_credential(PASSWORD), SECRET)

    def test_unknown_name_is_rejected(self):
        with self.assertRaises(ValueError):
            self.account_1.set_credential("pasword", SECRET)

        with self.assertRaises(ValueError):
            self.account_1.get_credential("pasword")

        self.assertEqual(CalendarCredential.objects.count(), 0)

    def test_duplicate_credential_is_rejected_by_database(self):
        self.account_1.set_credential(PASSWORD, SECRET)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CalendarCredential.objects.create(
                    calendar_account=self.account_1,
                    name=PASSWORD,
                    encrypted_value="autre-valeur",
                )

    def test_wrong_key_cannot_read_credential(self):
        self.account_1.set_credential(PASSWORD, SECRET)

        with override_settings(
            CALENDAR_ENCRYPTION_KEY=Fernet.generate_key().decode()
        ):
            with self.assertRaises(InvalidToken):
                self.account_1.get_credential(PASSWORD)

    def test_deleting_account_deletes_credentials(self):
        self.account_1.set_credential(PASSWORD, SECRET)
        self.account_2.set_credential(PASSWORD, SECRET)

        self.account_1.delete()

        credential = CalendarCredential.objects.get()
        self.assertEqual(credential.calendar_account, self.account_2)

    def test_set_value_does_not_save(self):
        credential = CalendarCredential(
            calendar_account=self.account_1,
            name=PASSWORD,
        )
        credential.set_value(SECRET)

        self.assertEqual(credential.get_value(), SECRET)
        self.assertEqual(CalendarCredential.objects.count(), 0)

    def test_str_does_not_expose_value(self):
        self.account_1.set_credential(PASSWORD, SECRET)
        credential = self.account_1.credentials.get()

        self.assertNotIn(SECRET, str(credential))
        self.assertNotIn(credential.encrypted_value, str(credential))
