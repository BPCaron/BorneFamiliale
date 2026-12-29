from django.test import TestCase
from unittest.mock import patch

from calendars.models import Calendar, CalendarProvider
from calendars.services.sync import sync_calendars

from .helpers import create_calendar_account, create_calendars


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

        self.assertEqual(len(calendars), 7)
        self.assertEqual(len(calendars.filter(calendar_account=self.account_1)), 4)
        self.assertEqual(len(calendars.filter(calendar_account=self.account_2)), 3)
        self.assertEqual(new_calendar.name, "Nouveau calendrier")
        self.assertEqual(new_calendar.calendar_account, self.account_1)

        mock_get_provider.assert_called_once_with(
            CalendarProvider.ICLOUD
        )

        mock_provider.get_calendars.assert_called_once_with(
            self.account_1
        )