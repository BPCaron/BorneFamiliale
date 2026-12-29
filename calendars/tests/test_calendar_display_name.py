from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from unittest.mock import patch
from calendars.services.sync import sync_calendars
from .helpers import create_calendars


class CalendarTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.calendar_1, cls.calendar_2, cls.calendar_3 = create_calendars()

    def setUp(self):
        self.url = reverse("calendar-list")


    def get_calendars_by_id(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        calendars = {
            calendar["id"]: calendar
            for calendar in response.data
        }

        return calendars

    def test_calendar_display_names(self):
        calendars = self.get_calendars_by_id()

        calendar_1 = calendars[self.calendar_1.id]

        self.assertEqual(calendar_1["display_name"], "")
        self.assertEqual(calendar_1["effective_name"], self.calendar_1.name)
        self.assertEqual(calendar_1["name"], self.calendar_1.name)

        calendar_2 = calendars[self.calendar_2.id]
        
        self.assertEqual(calendar_2["display_name"], "Calendrier personnel")
        self.assertEqual(calendar_2["effective_name"], self.calendar_2.display_name)
        self.assertEqual(calendar_2["name"], self.calendar_2.name)

        calendar_3 = calendars[self.calendar_3.id]
        
        self.assertEqual(calendar_3["display_name"], "")
        self.assertEqual(calendar_3["effective_name"], self.calendar_3.name)
        self.assertEqual(calendar_3["name"], self.calendar_3.name)

    def test_whitespace_display_name(self):
        self.calendar_1.display_name = "   "
        self.calendar_1.save(update_fields=["display_name"])

        calendars = self.get_calendars_by_id()

        calendar_1 = calendars[self.calendar_1.id]

        self.assertEqual(calendar_1["display_name"], "   ")
        self.assertEqual(calendar_1["effective_name"], self.calendar_1.name)
        self.assertEqual(calendar_1["name"], self.calendar_1.name)


    def test_trimmed_display_name(self):
        self.calendar_1.display_name = "  Famille  "
        self.calendar_1.save(update_fields=["display_name"])

        calendars = self.get_calendars_by_id()

        calendar_1 = calendars[self.calendar_1.id]

        self.assertEqual(calendar_1["display_name"], "  Famille  ")
        self.assertEqual(calendar_1["effective_name"], "Famille")
        self.assertEqual(calendar_1["name"], self.calendar_1.name)

    def test_calendar_string_representation(self):
        self.assertEqual(str(self.calendar_1), "Test Calendar 1")
        self.assertEqual(str(self.calendar_2), "Calendrier personnel")
        self.calendar_2.display_name = "  Famille  "
        self.assertEqual(str(self.calendar_2), "Famille")

    def test_sync_preserves_calendar_display_name(self):
        calendar = self.calendar_1
        calendar.display_name = "Famille"
        calendar.save(update_fields=["display_name"])

        remote_calendars = [
            {
                "id": calendar.remote_id,
                "name": "Family",
                "url": calendar.url,
                "components": ["VEVENT"],
            }
        ]

        with patch(
                "calendars.services.sync.get_provider",
        ) as mock_get_provider:
            mock_provider = mock_get_provider.return_value

            mock_provider.get_calendars.return_value = remote_calendars

            sync_calendars(calendar.calendar_account)

        calendar.refresh_from_db()

        self.assertEqual(calendar.name, "Family")
        self.assertEqual(calendar.display_name, "Famille")
        self.assertEqual(calendar.effective_name, "Famille")
        self.assertEqual(str(calendar), "Famille")


        mock_get_provider.assert_called_once_with(
            calendar.calendar_account.provider
        )

        mock_provider.get_calendars.assert_called_once_with(
            calendar.calendar_account
        )