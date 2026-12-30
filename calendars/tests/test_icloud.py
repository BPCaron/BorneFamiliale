from unittest.mock import patch
from django.test import TestCase

from calendars.services.icloud import get_events

from .helpers import create_calendar_account, create_calendars


class ICloudTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.account = create_calendar_account()

        cls.calendar_1, cls.calendar_2, cls.calendar_3 = (
            create_calendars(cls.account)
        )

    def test_get_events_without_date_restriction(self):
        with patch(
            "calendars.services.icloud.get_client"
        ) as mock_get_client:

            mock_client = mock_get_client.return_value.__enter__.return_value
            mock_principal = mock_client.principal.return_value
            mock_calendar = mock_principal.calendar.return_value

            mock_calendar.search.return_value = []

            result = get_events(self.calendar_1)

        mock_get_client.assert_called_once_with(self.account)

        mock_client.principal.assert_called_once()

        mock_principal.calendar.assert_called_once_with(
            cal_id=self.calendar_1.remote_id,
        )

        mock_calendar.search.assert_called_once_with(
            event=True,
            expand=False,
        )

        self.assertEqual(result, [])