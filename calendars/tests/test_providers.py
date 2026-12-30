from django.test import SimpleTestCase

from calendars.models import CalendarProvider
from calendars.services.providers.base import BaseCalendarProvider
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


    def test_unimplemented_provider(self):
        with self.assertRaises(ValueError):
            provider = get_provider(CalendarProvider.GOOGLE)

    def test_incomplete_provider(self):
        class IncompleteProvider(BaseCalendarProvider):
            pass

        with self.assertRaises(TypeError):
            IncompleteProvider()


