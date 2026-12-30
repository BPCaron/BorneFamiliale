from cryptography.fernet import Fernet
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from calendars.models import (
    CalendarAccount,
    CalendarCredential,
    CalendarCredentialName,
    CalendarProvider,
)

from .helpers import create_calendar_account

PASSWORD = CalendarCredentialName.PASSWORD
SECRET = "secret-initial"


@override_settings(
    CALENDAR_ENCRYPTION_KEY=Fernet.generate_key().decode()
)
class CredentialAdminTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin_user = get_user_model().objects.create_superuser(
            email="admin@example.com",
            password="admin-password",
        )
        cls.account = create_calendar_account(email="bruno@example.com")

    def setUp(self):
        self.client.force_login(self.admin_user)
        self.url = reverse(
            "admin:calendars_calendaraccount_change",
            args=[self.account.pk],
        )

    def post_account(self, *rows, url=None, **overrides):
        data = {
            "user": self.account.user_id,
            "provider": CalendarProvider.ICLOUD.value,
            "email": self.account.email,
            "display_name": "",
            "is_active": "on",
            "credentials-TOTAL_FORMS": len(rows),
            "credentials-INITIAL_FORMS": sum("id" in row for row in rows),
        }
        data.update(overrides)

        for index, row in enumerate(rows):
            for field, value in row.items():
                data[f"credentials-{index}-{field}"] = value

        return self.client.post(url or self.url, data)

    def existing_row(self, **values):
        credential = self.account.credentials.get()

        return {
            "id": credential.pk,
            "calendar_account": self.account.pk,
            "name": credential.name,
            "new_value": "",
            **values,
        }

    def assertRowError(self, response, field):
        self.assertEqual(response.status_code, 200)
        formset = response.context["inline_admin_formsets"][0].formset
        self.assertIn(field, formset.forms[0].errors)

    def test_create_credential(self):
        response = self.post_account(
            {"name": PASSWORD.value, "new_value": SECRET},
        )

        self.assertRedirects(
            response, reverse("admin:calendars_calendaraccount_changelist")
        )
        self.assertEqual(self.account.get_credential(PASSWORD), SECRET)
        self.assertNotIn(
            SECRET, self.account.credentials.get().encrypted_value
        )

    def test_create_account_with_credential(self):
        self.post_account(
            {"name": PASSWORD.value, "new_value": SECRET},
            url=reverse("admin:calendars_calendaraccount_add"),
            email="marie@example.com",
        )

        account = CalendarAccount.objects.get(email="marie@example.com")
        self.assertEqual(account.get_credential(PASSWORD), SECRET)

    def test_value_is_required_on_creation(self):
        response = self.post_account(
            {"name": PASSWORD.value, "new_value": ""},
        )

        self.assertRowError(response, "new_value")
        self.assertEqual(CalendarCredential.objects.count(), 0)

    def test_replace_value(self):
        self.account.set_credential(PASSWORD, SECRET)

        self.post_account(self.existing_row(new_value="nouveau-secret"))

        self.assertEqual(
            self.account.get_credential(PASSWORD), "nouveau-secret"
        )

    def test_empty_value_keeps_secret(self):
        self.account.set_credential(PASSWORD, SECRET)
        before = self.account.credentials.get()

        self.post_account(self.existing_row(), display_name="Nouveau nom")

        self.account.refresh_from_db()
        self.assertEqual(self.account.display_name, "Nouveau nom")

        after = self.account.credentials.get()
        self.assertEqual(after.encrypted_value, before.encrypted_value)
        self.assertEqual(after.updated_at, before.updated_at)

    def test_delete_credential(self):
        self.account.set_credential(PASSWORD, SECRET)

        self.post_account(self.existing_row(DELETE="on"))

        self.assertEqual(CalendarCredential.objects.count(), 0)
        self.assertTrue(
            CalendarAccount.objects.filter(pk=self.account.pk).exists()
        )

    def test_page_does_not_expose_secret(self):
        self.account.set_credential(PASSWORD, SECRET)
        credential = self.account.credentials.get()

        response = self.client.get(self.url)

        self.assertContains(response, 'type="password"')
        self.assertContains(response, 'name="credentials-0-new_value"')
        self.assertNotContains(response, SECRET)
        self.assertNotContains(response, credential.encrypted_value)
        self.assertNotContains(response, "encrypted_value")

    def test_submitted_secret_is_not_returned_after_error(self):
        response = self.post_account(
            {"name": PASSWORD.value, "new_value": SECRET},
            email="courriel-invalide",
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, SECRET)
        self.assertEqual(CalendarCredential.objects.count(), 0)

    def test_history_does_not_expose_secret(self):
        self.post_account(
            {"name": PASSWORD.value, "new_value": SECRET},
        )

        self.assertNotIn(SECRET, LogEntry.objects.get().change_message)
