from io import StringIO
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.test import TestCase

from .helpers import create_calendar_account, create_calendars

COMMAND = "calendars.management.commands.sync_calendars"
EMPTY_RESULT = {"success": [], "failed": []}


class SyncCalendarsCommandTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.account = create_calendar_account(email="bruno@example.com")
        # calendar_1 et calendar_2 sont actifs, calendar_3 est inactif.
        cls.calendar_1, cls.calendar_2, cls.calendar_3 = create_calendars(
            cls.account
        )

    def run_command(self, **options):
        out = StringIO()
        call_command("sync_calendars", stdout=out, **options)
        return out.getvalue()

    def remote_calendars(self):
        return [
            {
                "id": calendar.remote_id,
                "name": calendar.name,
                "url": calendar.url,
                "components": calendar.components,
            }
            for calendar in self.account.calendars.all()
        ]

    def test_sync_all_accounts(self):
        with patch(f"{COMMAND}.sync_account") as mock_sync_account:
            with patch(
                f"{COMMAND}.sync_all", return_value=EMPTY_RESULT
            ) as mock_sync_all:
                output = self.run_command()

        mock_sync_all.assert_called_once_with(force=False)
        mock_sync_account.assert_not_called()
        self.assertIn("Synchronisation terminée avec succès.", output)

    def test_sync_specific_account(self):
        with patch(f"{COMMAND}.sync_all") as mock_sync_all:
            with patch(
                f"{COMMAND}.sync_account", return_value=EMPTY_RESULT
            ) as mock_sync_account:
                self.run_command(account=self.account.id)

        mock_sync_account.assert_called_once_with(self.account, force=False)
        mock_sync_all.assert_not_called()

    def test_force_sync(self):
        with patch(
            f"{COMMAND}.sync_all", return_value=EMPTY_RESULT
        ) as mock_sync_all:
            output = self.run_command(force=True)

        mock_sync_all.assert_called_once_with(force=True)
        self.assertIn("Synchronisation forcée...", output)

        with patch(
            f"{COMMAND}.sync_account", return_value=EMPTY_RESULT
        ) as mock_sync_account:
            self.run_command(account=self.account.id, force=True)

        mock_sync_account.assert_called_once_with(self.account, force=True)

    def test_unknown_account(self):
        with patch(f"{COMMAND}.sync_account") as mock_sync_account:
            with self.assertRaisesMessage(CommandError, "inexistant ou inactif"):
                self.run_command(account=999_999)

        mock_sync_account.assert_not_called()

    def test_inactive_account(self):
        self.account.is_active = False
        self.account.save(update_fields=["is_active"])

        with patch(f"{COMMAND}.sync_account") as mock_sync_account:
            with self.assertRaisesMessage(CommandError, "inexistant ou inactif"):
                self.run_command(account=self.account.id)

        mock_sync_account.assert_not_called()

    def test_calendar_failure_output(self):
        def fake_get_events(calendar):
            if calendar == self.calendar_1:
                raise ConnectionError("Calendrier inaccessible")
            return []

        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_calendars.return_value = self.remote_calendars()
            mock_provider.get_events.side_effect = fake_get_events

            with self.assertLogs("calendars.services.sync", level="ERROR"):
                output = self.run_command()

        self.assertIn("Calendriers synchronisés : 1", output)
        self.assertIn("Calendriers en échec : 1", output)
        self.assertIn("Comptes en échec : 0", output)
        self.assertIn("Synchronisation terminée avec des erreurs.", output)

    def test_account_failure_output(self):
        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_get_provider.return_value.get_calendars.side_effect = (
                ConnectionError("Fournisseur inaccessible")
            )

            with self.assertLogs("calendars.services.sync", level="ERROR"):
                output = self.run_command()

        self.assertIn("Calendriers synchronisés : 0", output)
        self.assertIn("Calendriers en échec : 0", output)
        self.assertIn("Comptes en échec : 1", output)
        self.assertIn("Synchronisation terminée avec des erreurs.", output)

    def test_specific_account_failure(self):
        with patch(
            f"{COMMAND}.sync_account",
            side_effect=ConnectionError("Fournisseur inaccessible"),
        ):
            with self.assertRaisesMessage(
                CommandError, "Échec de synchronisation du compte"
            ):
                self.run_command(account=self.account.id)