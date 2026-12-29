from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from django.core.exceptions import ValidationError
from unittest.mock import patch
from calendars.services.sync import sync_calendars

from .helpers import create_calendars


class CalendarTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.calendar_1, cls.calendar_2, cls.calendar_3 = create_calendars()

    def setUp(self):
        self.url = reverse("calendar-list")

    def test_calendar_default_colors(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)

        for calendar in response.data:
            self.assertEqual(calendar["color"], "#CBD5E1")
            self.assertEqual(calendar["text_color"], "")

    def test_calendar_custom_colors(self):
        calendar_1 = self.calendar_1
        calendar_1.color = "#0000FF"
        calendar_1.text_color = "#FFFFFF"
        calendar_1.save()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)

        calendar = next(
            calendar for calendar in response.data
            if calendar["id"] == calendar_1.id
        )

        self.assertEqual(calendar["color"], "#0000FF")
        self.assertEqual(calendar["text_color"], "#FFFFFF")

    def test_invalid_background_color(self):
        calendar_1 = self.calendar_1
        calendar_1.color = "#0000FZ"

        with self.assertRaises(ValidationError) as context:
            calendar_1.full_clean()

        self.assertIn("color", context.exception.message_dict)

    def test_invalid_text_color(self):
        calendar_1 = self.calendar_1
        calendar_1.text_color = "#0000FZ"

        with self.assertRaises(ValidationError) as context:
            calendar_1.full_clean()

        self.assertIn("text_color", context.exception.message_dict)

    def test_empty_text_color(self):
        calendar_1 = self.calendar_1
        calendar_1.text_color = ""

        calendar_1.full_clean()

    def test_sync_preserves_calendar_colors(self):
        # 1. Personnaliser le calendrier local
        calendar = self.calendar_1
        calendar.color = "#0000FF"
        calendar.text_color = "#FFFFFF"
        calendar.save()

        # 2. Simuler les données provenant d'iCloud
        remote_calendars = [
            {
                "id": calendar.remote_id,
                "name": "Calendrier renommé",
                "url": calendar.url,
                "components": ["VEVENT"],
            }
        ]

        # 3. Exécuter la synchronisation sans contacter iCloud
        with patch(
                "calendars.services.sync.get_provider",
        ) as mock_get_provider:
            mock_provider = mock_get_provider.return_value

            mock_provider.get_calendars.return_value = remote_calendars

            sync_calendars(calendar.calendar_account)

        # 4. Recharger le calendrier depuis SQLite
        calendar.refresh_from_db()

        # 5. Vérifier le résultat
        self.assertEqual(calendar.name, "Calendrier renommé")
        self.assertEqual(calendar.color, "#0000FF")
        self.assertEqual(calendar.text_color, "#FFFFFF")

        mock_get_provider.assert_called_once_with(
            calendar.calendar_account.provider
        )

        mock_provider.get_calendars.assert_called_once_with(
            calendar.calendar_account
        )
