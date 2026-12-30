from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from calendars.models import Calendar, CalendarProvider, Event
from calendars.services.sync import (
    sync_calendars,
    sync_events,
    sync_account,
    sync_all,
)

from .helpers import (
    create_calendar_account,
    create_calendars,
    create_event,
    dt,
)


class CalendarSyncTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.account_1 = create_calendar_account(
            email='bruno@example.com',
            provider = CalendarProvider.ICLOUD
        )

        cls.account_2 = create_calendar_account(
            email='marie@exemple.com',
            provider = CalendarProvider.GOOGLE
        )

        cls.calendar_1, cls.calendar_2, cls.calendar_3 = create_calendars(
            cls.account_1
        )

        cls.calendar_4, cls.calendar_5, cls.calendar_6 = create_calendars(
            cls.account_2
        )

    def test_sync_creates_calendar_for_account(self):
        remote_calendars = [
            {
                "id": calendar.remote_id,
                "name": calendar.name,
                "url": calendar.url,
                "components": calendar.components,
            }
            for calendar in self.account_1.calendars.all()
        ]
        remote_calendars.append({
            "id": "test-calendars-4",
            "name": "Nouveau calendrier",
            "url": "https://example.com/calendars/4/",
            "components": ["VEVENT"],
        })

        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_calendars.return_value = remote_calendars

            sync_calendars(self.account_1)

        calendars = Calendar.objects.all()
        new_calendar = calendars.get(remote_id="test-calendars-4", calendar_account=self.account_1)

        self.assertEqual(Calendar.objects.count(), 7)
        self.assertEqual(self.account_1.calendars.count(), 4)
        self.assertEqual(self.account_2.calendars.count(), 3)
        self.assertEqual(new_calendar.name, "Nouveau calendrier")
        self.assertEqual(new_calendar.calendar_account, self.account_1)

        mock_get_provider.assert_called_once_with(
            CalendarProvider.ICLOUD
        )

        mock_provider.get_calendars.assert_called_once_with(
            self.account_1
        )


    def test_same_remote_id_different_accounts(self):
        remote_calendars = [
            {
                "id": calendar.remote_id,
                "name": calendar.name,
                "url": calendar.url,
                "components": calendar.components,
            }
            for calendar in self.account_1.calendars.all()
        ]

        calendars = Calendar.objects.all()
        calendar_1 = calendars.get(remote_id="test-calendars-1", calendar_account=self.account_1)
        calendar_4 = calendars.get(remote_id="test-calendars-1", calendar_account=self.account_2)

        for remote_calendar in remote_calendars:
            if remote_calendar["id"] == calendar_1.remote_id:
                remote_calendar["name"] = "Calendrier iCloud renommé"

        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_calendars.return_value = remote_calendars

            sync_calendars(self.account_1)

        calendar_1.refresh_from_db()
        calendar_4.refresh_from_db()

        self.assertEqual(calendar_1.name, "Calendrier iCloud renommé")
        self.assertEqual(calendar_4.name, "Test Calendar 1")
        self.assertEqual(calendar_1.remote_id, calendar_4.remote_id)

        self.assertEqual(Calendar.objects.count(), 6)
        self.assertEqual(self.account_1.calendars.count(), 3)
        self.assertEqual(self.account_2.calendars.count(), 3)


        mock_get_provider.assert_called_once_with(
            CalendarProvider.ICLOUD
        )

        mock_provider.get_calendars.assert_called_once_with(
            self.account_1
        )

    def test_sync_deletes_missing_calendars(self):
        remote_calendars = [
            {
                "id": calendar.remote_id,
                "name": calendar.name,
                "url": calendar.url,
                "components": calendar.components,
            }
            for calendar in self.account_1.calendars.all().exclude(remote_id="test-calendars-2")
        ]

        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_calendars.return_value = remote_calendars

            sync_calendars(self.account_1)

        self.assertEqual(Calendar.objects.count(), 5)
        self.assertEqual(self.account_1.calendars.count(), 2)
        self.assertEqual(self.account_2.calendars.count(), 3)
        self.assertFalse(
            Calendar.objects.filter(pk=self.calendar_2.pk).exists()
        )
        self.assertTrue(Calendar.objects.filter(pk=self.calendar_1.pk).exists())
        self.assertTrue(Calendar.objects.filter(pk=self.calendar_3.pk).exists())
        self.assertTrue(Calendar.objects.filter(pk=self.calendar_5.pk).exists())

        mock_get_provider.assert_called_once_with(
            CalendarProvider.ICLOUD
        )

        mock_provider.get_calendars.assert_called_once_with(
            self.account_1
        )

    def test_sync_preserves_local_customizations(self):
        # Un calendrier partagé en double est désactivé dans l'admin :
        # la synchronisation ne doit jamais le réactiver.
        customizations = {
            "is_active": False,
            "display_name": "Famille (copie)",
            "color": "#112233",
            "text_color": "#FFFFFF",
        }
        Calendar.objects.filter(pk=self.calendar_1.pk).update(
            **customizations
        )

        remote_calendars = [
            {
                "id": calendar.remote_id,
                "name": f"{calendar.name} renommé",
                "url": calendar.url,
                "components": calendar.components,
            }
            for calendar in self.account_1.calendars.all()
        ]

        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_calendars.return_value = remote_calendars

            sync_calendars(self.account_1)

        self.calendar_1.refresh_from_db()

        # Le nom distant change : la synchronisation a bien eu lieu.
        self.assertEqual(self.calendar_1.name, "Test Calendar 1 renommé")

        for field, value in customizations.items():
            with self.subTest(field=field):
                self.assertEqual(getattr(self.calendar_1, field), value)

        # Un calendrier actif reste actif.
        self.calendar_2.refresh_from_db()
        self.assertTrue(self.calendar_2.is_active)

    def test_sync_preserves_calendars_on_provider_failure(self):
        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_calendars.side_effect = ConnectionError(
                "Fournisseur inaccessible"
            )
            with self.assertRaises(ConnectionError):
                sync_calendars(self.account_1)


        self.assertEqual(Calendar.objects.count(), 6)
        self.assertEqual(self.account_1.calendars.count(), 3)
        self.assertEqual(self.account_2.calendars.count(), 3)


        mock_get_provider.assert_called_once_with(
            CalendarProvider.ICLOUD
        )

        mock_provider.get_calendars.assert_called_once_with(
            self.account_1
        )

    def test_sync_skips_inactive_accounts(self):
        self.account_2.is_active = False
        self.account_2.save(update_fields=["is_active"])

        with patch(
                "calendars.services.sync.sync_account",
                return_value={"success": [], "failed": []},
        ) as mock_sync_account:
            result = sync_all()

        mock_sync_account.assert_called_once_with(
            self.account_1,
            force=False,
        )
        self.assertEqual(result["success"], [])
        self.assertEqual(result["failed"], [])

    def test_sync_continues_after_account_failure(self):
        expected_success = {
            "id": self.calendar_4.id,
            "name": self.calendar_4.name,
            "type": "calendar",
        }

        def fake_sync_account(account, force=False):
            if account == self.account_1:
                raise ConnectionError("Fournisseur inaccessible")

            return {
                "success": [expected_success],
                "failed": [],
            }

        with patch(
                "calendars.services.sync.sync_account",
                side_effect=fake_sync_account,
        ) as mock_sync_account:
            result = sync_all()

        mock_sync_account.assert_any_call(
            self.account_1,
            force=False,
        )

        mock_sync_account.assert_any_call(
            self.account_2,
            force=False,
        )

        self.assertEqual(mock_sync_account.call_count, 2)
        self.assertEqual(result["success"], [expected_success])
        self.assertEqual(result["failed"], [{
            "id": self.account_1.id,
            "name": self.account_1.effective_name,
            "type": "account",
        }])

    def test_account_last_sync_on_success(self):
        self.assertIsNone(self.account_1.last_sync)

        with patch(
                "calendars.services.sync.sync_calendars"
        ) as mock_calendars:
            with patch(
                    "calendars.services.sync.sync_events"
            ) as mock_events:
                before = timezone.now()
                result = sync_account(self.account_1)
                after = timezone.now()

        self.account_1.refresh_from_db()

        mock_calendars.assert_called_once_with(
            self.account_1,
        )

        self.assertEqual(mock_events.call_count, 2)
        self.assertEqual(len(result["success"]), 2)
        self.assertEqual(result["failed"], [])
        self.assertIsNotNone(self.account_1.last_sync)
        self.assertGreaterEqual(self.account_1.last_sync, before)
        self.assertLessEqual(self.account_1.last_sync, after)

        mock_events.assert_any_call(
            self.calendar_1,
            force=False,
        )

        mock_events.assert_any_call(
            self.calendar_2,
            force=False,
        )
        self.account_2.refresh_from_db()
        self.assertIsNone(self.account_2.last_sync)

    def test_account_last_sync_on_failure(self):
        previous_sync = timezone.now() - timedelta(days=1)

        self.account_1.last_sync = previous_sync
        self.account_1.save(update_fields=["last_sync"])

        def fake_sync_events(calendar, force=False):
            if calendar == self.calendar_1:
                raise ConnectionError("Calendrier inaccessible")

        with patch(
                "calendars.services.sync.sync_calendars"
        ) as mock_calendars:
            with patch(
                    "calendars.services.sync.sync_events",
                    side_effect=fake_sync_events,
            ) as mock_events:
                result = sync_account(self.account_1)

        mock_calendars.assert_called_once_with(
            self.account_1,
        )
        self.assertEqual(mock_events.call_count, 2)
        self.assertEqual(len(result["success"]), 1)
        self.assertEqual(len(result["failed"]), 1)
        self.assertEqual(result["failed"], [{
            "id": self.calendar_1.id,
            "name": self.calendar_1.name,
            "type": "calendar",
        }])

        self.assertEqual(result["success"], [{
            "id": self.calendar_2.id,
            "name": self.calendar_2.name,
            "type": "calendar",
        }])
        self.account_1.refresh_from_db()

        self.assertEqual(self.account_1.last_sync, previous_sync)
        mock_events.assert_any_call(self.calendar_1, force=False)
        mock_events.assert_any_call(self.calendar_2, force=False)

    def test_sync_preserves_calendars_on_empty_response(self):
        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_calendars.return_value = []

            with self.assertRaises(ValueError):
                sync_calendars(self.account_1)

        self.assertEqual(Calendar.objects.count(), 6)
        self.assertEqual(self.account_1.calendars.count(), 3)
        self.assertEqual(self.account_2.calendars.count(), 3)

        mock_get_provider.assert_called_once_with(
            CalendarProvider.ICLOUD
        )

        mock_provider.get_calendars.assert_called_once_with(
            self.account_1
        )

    def test_sync_accepts_empty_account(self):
        account = create_calendar_account(
            email="empty@example.com",
            provider=CalendarProvider.ICLOUD,
        )

        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_calendars.return_value = []

            sync_calendars(account)

        self.assertEqual(Calendar.objects.count(), 6)
        self.assertEqual(self.account_1.calendars.count(), 3)
        self.assertEqual(self.account_2.calendars.count(), 3)
        self.assertEqual(account.calendars.count(), 0)

        mock_get_provider.assert_called_once_with(
            CalendarProvider.ICLOUD
        )

        mock_provider.get_calendars.assert_called_once_with(
            account
        )

    def test_sync_deletes_last_event_on_empty_response(self):
        create_event(
            calendar=self.calendar_1,
            uid="event-1",
            title="Dernier événement",
        )
        other_event = create_event(
            calendar=self.calendar_2,
            uid="event-2",
            title="Autre calendrier",
        )

        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_events.return_value = []

            with self.assertLogs("calendars.services.sync", level="WARNING"):
                sync_events(self.calendar_1)

        self.assertEqual(self.calendar_1.events.count(), 0)
        self.assertTrue(Event.objects.filter(pk=other_event.pk).exists())

        self.calendar_1.refresh_from_db()
        self.assertIsNotNone(self.calendar_1.last_sync)

        mock_get_provider.assert_called_once_with(
            CalendarProvider.ICLOUD
        )

        mock_provider.get_events.assert_called_once_with(
            self.calendar_1
        )

    def test_sync_accepts_empty_calendar(self):
        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_events.return_value = []

            sync_events(self.calendar_1)

        self.assertEqual(Event.objects.count(), 0)
        self.assertEqual(self.calendar_1.events.count(), 0)

        self.calendar_1.refresh_from_db()
        self.assertIsNotNone(self.calendar_1.last_sync)

        mock_get_provider.assert_called_once_with(
            CalendarProvider.ICLOUD
        )

        mock_provider.get_events.assert_called_once_with(
            self.calendar_1
        )

    def test_sync_preserves_events_on_provider_failure(self):
        event = create_event(
            calendar=self.calendar_1,
            uid="event-1",
            title="Événement à conserver",
        )

        previous_sync = timezone.now() - timedelta(days=1)

        self.calendar_1.last_sync = previous_sync
        self.calendar_1.save(update_fields=["last_sync"])

        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_events.side_effect = ConnectionError(
                "Fournisseur inaccessible"
            )

            with self.assertRaises(ConnectionError):
                sync_events(self.calendar_1)

        self.assertEqual(Event.objects.count(), 1)
        self.assertTrue(Event.objects.filter(pk=event.pk).exists())

        self.calendar_1.refresh_from_db()
        self.assertEqual(self.calendar_1.last_sync, previous_sync)

        mock_get_provider.assert_called_once_with(
            CalendarProvider.ICLOUD
        )

        mock_provider.get_events.assert_called_once_with(
            self.calendar_1
        )

    def test_force_sync_deletes_last_event_on_empty_response(self):
        create_event(
            calendar=self.calendar_1,
            uid="event-1",
            title="Dernier événement",
        )
        other_event = create_event(
            calendar=self.calendar_2,
            uid="event-2",
            title="Autre calendrier",
        )

        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_events.return_value = []

            with self.assertLogs("calendars.services.sync", level="WARNING"):
                sync_events(self.calendar_1, force=True)

        self.assertEqual(self.calendar_1.events.count(), 0)
        self.assertTrue(Event.objects.filter(pk=other_event.pk).exists())

        self.calendar_1.refresh_from_db()
        self.assertIsNotNone(self.calendar_1.last_sync)

        mock_get_provider.assert_called_once_with(
            CalendarProvider.ICLOUD
        )

        mock_provider.get_events.assert_called_once_with(
            self.calendar_1
        )

    def remote_event(self, uid, **overrides):
        event = {
            "uid": uid,
            "title": "Souper",
            "location": "Maison",
            "description": "Apporter le dessert",
            "start": dt(2027, 1, 12, 18),
            "end": dt(2027, 1, 12, 20),
            "start_date": None,
            "end_date": None,
            "is_all_day": False,
            "is_recurring": False,
            "rrule": "",
            "recurrence_id": "",
            "remote_url": f"https://example.com/calendars/1/{uid}.ics",
            "raw_data": "BEGIN:VCALENDAR",
            "etag": "etag-1",
        }
        event.update(overrides)
        return event

    def run_sync_events(self, remote_events, force=False):
        with patch("calendars.services.sync.get_provider") as mock_get_provider:
            mock_provider = mock_get_provider.return_value
            mock_provider.get_events.return_value = remote_events
            sync_events(self.calendar_1, force=force)

    def test_sync_creates_event(self):
        remote_event = self.remote_event("event-1")

        self.run_sync_events([remote_event])

        event = Event.objects.get()
        self.assertEqual(event.calendar, self.calendar_1)

        for field, value in remote_event.items():
            with self.subTest(field=field):
                self.assertEqual(getattr(event, field), value)

    def test_sync_updates_event_only_when_etag_changes(self):
        self.run_sync_events([
            self.remote_event("event-1"),
            self.remote_event("event-2"),
        ])
        event_1 = Event.objects.get(uid="event-1")
        event_2 = Event.objects.get(uid="event-2")

        changes = {
            "title": "Souper déplacé",
            "start": dt(2027, 1, 13, 18),
            "end": dt(2027, 1, 13, 20),
        }
        remote_events = [
            self.remote_event("event-1", etag="etag-2", **changes),
            # Même etag : l'événement est considéré comme inchangé.
            self.remote_event("event-2", etag="etag-1", **changes),
        ]

        self.run_sync_events(remote_events)

        self.assertEqual(Event.objects.count(), 2)

        event_1.refresh_from_db()
        self.assertEqual(event_1.title, "Souper déplacé")
        self.assertEqual(event_1.start, dt(2027, 1, 13, 18))
        self.assertEqual(event_1.end, dt(2027, 1, 13, 20))
        self.assertEqual(event_1.etag, "etag-2")

        event_2.refresh_from_db()
        self.assertEqual(event_2.title, "Souper")

        # force=True ignore l'optimisation basée sur les etags.
        self.run_sync_events(remote_events, force=True)

        event_2.refresh_from_db()
        self.assertEqual(event_2.title, "Souper déplacé")

    def test_sync_deletes_only_missing_event(self):
        self.run_sync_events([
            self.remote_event("event-1"),
            self.remote_event("event-2"),
        ])
        kept_event = Event.objects.get(uid="event-1")
        other_event = create_event(
            calendar=self.calendar_2,
            uid="event-2",
            title="Autre calendrier",
        )

        self.run_sync_events([self.remote_event("event-1")])

        self.assertCountEqual(
            Event.objects.values_list("pk", flat=True),
            [kept_event.pk, other_event.pk],
        )
