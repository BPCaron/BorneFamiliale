from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from datetime import date

from .helpers import create_calendars, create_events
from calendars.serializers import EventSerializer

class CalendarEventsTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.calendar_1, cls.calendar_2, cls.calendar_3 = create_calendars()

        cls.events = create_events(
            cls.calendar_1,
            cls.calendar_2,
            cls.calendar_3,
        )

    def setUp(self):
        self.url = reverse("event-list")

    def test_filter_by_active_and_inactive_calendars(self):
        params = {
            "calendars": f"{self.calendar_2.id},{self.calendar_3.id}",  # Django/DRF l'encodera automatiquement en 2%2C3
            "start": date(2027, 1, 10).isoformat(),  # "2027-01-01"
            "end": date(2027, 1, 17).isoformat(),    # "2027-02-01"
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["id"],
            self.events["event_20"].id,
        )
        self.assertEqual(
            response.data[0],
            EventSerializer(self.events["event_20"]).data,
        )

    def test_events_in_date_range(self):
        params = { # Django/DRF l'encodera automatiquement en 2%2C3
            "start": date(2027, 1, 10).isoformat(),  # "2027-01-01"
            "end": date(2027, 1, 17).isoformat(),  # "2027-02-01"
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        answer_ids_list = [event["id"] for event in response.data]
        expected_ids_list = [1,4,7,8,9,12,13,14,17,18,20]

        self.assertCountEqual(answer_ids_list, expected_ids_list)

    def test_filter_by_first_calendar(self):
        pass

    def test_filter_by_second_calendar(self):
        pass

    def test_filter_by_inactive_calendar(self):
        pass

    def test_filter_by_active_and_inactive_calendars(self):
        pass

    def test_filter_by_unknown_calendar(self):
        pass

    def test_filter_by_invalid_calendar(self):
        pass