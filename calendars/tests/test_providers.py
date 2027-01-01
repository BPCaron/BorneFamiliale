from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from calendars.models import CalendarProvider
from calendars.services.providers.base import BaseCalendarProvider
from calendars.services.providers.google import GoogleCalendarProvider
from calendars.services.providers.icloud import ICloudCalendarProvider
from calendars.services.providers.registry import get_provider


class CalendarProviderTest(SimpleTestCase):
    def test_get_icloud_provider(self):
        provider = get_provider(CalendarProvider.ICLOUD)
        self.assertIsInstance(provider, ICloudCalendarProvider)
        self.assertIsInstance(provider, BaseCalendarProvider)

    def test_unknown_provider(self):
        with self.assertRaises(ValueError):
            get_provider("unknown")

    def test_get_google_provider(self):
        provider = get_provider(CalendarProvider.GOOGLE)
        self.assertIsInstance(provider, GoogleCalendarProvider)
        self.assertIsInstance(provider, BaseCalendarProvider)

    def test_google_provider_get_calendars(self):
        account = Mock()

        with patch("calendars.services.providers.google.get_calendars") as mock_get_calendars:
            result = GoogleCalendarProvider().get_calendars(account)

        self.assertEqual(result, mock_get_calendars.return_value)
        mock_get_calendars.assert_called_once_with(account)

    def test_google_events_raise_instead_of_returning_empty_list(self):
        # Une liste vide ferait supprimer les événements locaux.
        with self.assertRaises(NotImplementedError):
            GoogleCalendarProvider().get_events(Mock())

    def test_incomplete_provider(self):
        class IncompleteProvider(BaseCalendarProvider):
            pass

        with self.assertRaises(TypeError):
            IncompleteProvider()
