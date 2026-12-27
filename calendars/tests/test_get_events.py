from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from datetime import date, timedelta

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
            "calendars": f"{self.calendar_2.id},{self.calendar_3.id}",
            "start": date(2027, 1, 10).isoformat(),
            "end": date(2027, 1, 17).isoformat(),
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
        params = {
            "start": date(2027, 1, 10).isoformat(),
            "end": date(2027, 1, 17).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        answer_ids_list = [event["id"] for event in response.data]
        expected_ids_list = [
            self.events[f"event_{i}"].id
            for i in [1, 4, 7, 8, 9, 12, 13, 14, 17, 18, 20]
        ]

        self.assertCountEqual(answer_ids_list, expected_ids_list)

    def test_filter_by_first_calendar(self):
        params = {
            "calendars": f"{self.calendar_1.id}",
            "start": date(2027, 1, 10).isoformat(),
            "end": date(2027, 1, 17).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        answer_ids_list = [event["id"] for event in response.data]
        expected_ids_list = [
            self.events[f"event_{i}"].id
            for i in [1, 4, 7, 8, 9, 12, 13, 14, 17, 18]
        ]

        self.assertCountEqual(answer_ids_list, expected_ids_list)

    def test_filter_by_second_calendar(self):
        params = {
            "calendars": f"{self.calendar_2.id}",
            "start": date(2027, 1, 10).isoformat(),
            "end": date(2027, 1, 17).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        answer_ids_list = [event["id"] for event in response.data]
        expected_ids_list = [
            self.events[f"event_{i}"].id
            for i in [20]
        ]

        self.assertCountEqual(answer_ids_list, expected_ids_list)

    def test_filter_by_inactive_calendar(self):
        params = {
            "calendars": f"{self.calendar_3.id}",
            "start": date(2027, 1, 10).isoformat(),
            "end": date(2027, 1, 17).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        self.assertEqual(response.data, [])


    def test_filter_by_unknown_calendar(self):
        params = {
            "calendars": "9999",
            "start": date(2027, 1, 10).isoformat(),
            "end": date(2027, 1, 17).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        self.assertEqual(response.data, [])

    def test_filter_by_invalid_calendar(self):
        params = {
            "calendars": "ABC",
            "start": date(2027, 1, 10).isoformat(),
            "end": date(2027, 1, 17).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_start(self):
        params = {
            "end": date(2027, 1, 17).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


    def test_missing_end(self):
        params = {
            "start": date(2027, 1, 10).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_both_dates(self):
        params = {
            "format": "json",
        }

        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_start_date(self):
        params = {
            "start": "abc",
            "end": date(2027, 1, 17).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_end_date(self):
        params = {
            "start": date(2027, 1, 10).isoformat(),
            "end": "2027-02-30",
            "format": "json",
        }

        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


    def test_end_before_start(self):
        params = {
            "start": date(2027, 1, 16).isoformat(),
            "end": date(2027, 1, 15).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


    def test_end_equals_start(self):
        params = {
            "start": date(2027, 1, 15).isoformat(),
            "end": date(2027, 1, 15).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)



    def test_maximum_date_range(self):
        params = {
            "start": date(2027, 1, 15).isoformat(),
            "end": (date(2027, 1, 15) + timedelta(days=366)).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


    def test_exceed_maximum_date_range(self):
        params = {
            "start": date(2027, 1, 15).isoformat(),
            "end": (date(2027, 1, 15) + timedelta(days=367)).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_events_sorted_chronologically(self):
        params = {
            "start": date(2027, 1, 10).isoformat(),
            "end": date(2027, 1, 17).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        answer_ids_list = [event["id"] for event in response.data]
        expected_ids_list = [
            self.events[f"event_{i}"].id
            for i in [7, 9, 14, 12, 17, 1, 20, 4, 18, 8, 13]
        ]

        self.assertEqual(answer_ids_list, expected_ids_list)