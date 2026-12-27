from datetime import date
from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse

from .helpers import create_calendars, create_recurring_events


class RecurringEventsTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.calendar_1, cls.calendar_2, cls.calendar_3 = create_calendars()

        cls.events = create_recurring_events(
            cls.calendar_1,
            cls.calendar_2,
            cls.calendar_3,
        )

    def setUp(self):
        self.url = reverse("event-list")


    def test_yearly_recurrence(self):
        params = {
            "start": date(2027, 1, 10).isoformat(),
            "end": date(2027, 1, 17).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        self.assertEqual(len(response.data), 1)

        event = response.data[0]

        self.assertEqual(
            event["calendar"],
            self.calendar_1.id,
        )



        self.assertEqual(
            event["id"],
            self.events["event_23"].id,
        )

        self.assertEqual(
            event["title"],
            "Anniversaire"
        )

        self.assertEqual(
            event["start_date"],
            "2027-01-12"
        )

        self.assertEqual(
            event["end_date"],
            "2027-01-13"
        )

        self.assertIsNone(event["start"])
        self.assertIsNone(event["end"])

        self.assertTrue(event["is_all_day"])
        self.assertTrue(event["is_recurring"])
        self.assertEqual(
            event["recurrence_id"],
            "2027-01-12"
        )

    def test_weekly_recurrence(self):
        params = {
            "start": date(2027, 2, 1).isoformat(),
            "end": date(2027, 3, 1).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        self.assertEqual(len(response.data), 4)

        expected_starts = [
            "2027-02-01T18:00:00-05:00",
            "2027-02-08T18:00:00-05:00",
            "2027-02-15T18:00:00-05:00",
            "2027-02-22T18:00:00-05:00",
        ]

        self.assertEqual(
            [event["start"] for event in response.data],
            expected_starts,
        )

        expected_ends = [
            "2027-02-01T19:00:00-05:00",
            "2027-02-08T19:00:00-05:00",
            "2027-02-15T19:00:00-05:00",
            "2027-02-22T19:00:00-05:00",
        ]

        self.assertEqual(
            [event["end"] for event in response.data],
            expected_ends,
        )

        expected_recurrence_ids = [
            "2027-02-01T23:00:00+00:00",
            "2027-02-08T23:00:00+00:00",
            "2027-02-15T23:00:00+00:00",
            "2027-02-22T23:00:00+00:00",

        ]

        self.assertEqual(
            [event["recurrence_id"] for event in response.data],
            expected_recurrence_ids,
        )

        for event in response.data:
            self.assertEqual(event["id"], self.events["event_24"].id)
            self.assertEqual(event["calendar"], self.calendar_1.id)
            self.assertTrue(event["is_recurring"])
            self.assertFalse(event["is_all_day"])
            self.assertIsNone(event["start_date"])
            self.assertIsNone(event["end_date"])

    def test_daily_recurrence_with_count(self):
        params = {
            "start": date(2027, 3, 1).isoformat(),
            "end": date(2027, 3, 15).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        self.assertEqual(len(response.data), 7)

        occurrences = [
            event for event in response.data
            if event["id"] == self.events["event_25"].id
        ]

        expected_starts = [
            "2027-03-01T09:00:00-05:00",
            "2027-03-02T09:00:00-05:00",
            "2027-03-03T09:00:00-05:00",
            "2027-03-04T09:00:00-05:00",
            "2027-03-05T09:00:00-05:00",
        ]

        self.assertEqual(
            [event["start"] for event in occurrences],
            expected_starts,
        )

        expected_ends = [
            "2027-03-01T10:00:00-05:00",
            "2027-03-02T10:00:00-05:00",
            "2027-03-03T10:00:00-05:00",
            "2027-03-04T10:00:00-05:00",
            "2027-03-05T10:00:00-05:00",
        ]

        self.assertEqual(
            [event["end"] for event in occurrences],
            expected_ends,
        )

        expected_recurrence_ids = [
            "2027-03-01T14:00:00+00:00",
            "2027-03-02T14:00:00+00:00",
            "2027-03-03T14:00:00+00:00",
            "2027-03-04T14:00:00+00:00",
            "2027-03-05T14:00:00+00:00",

        ]

        self.assertEqual(
            [event["recurrence_id"] for event in occurrences],
            expected_recurrence_ids,
        )

        for event in occurrences:
            self.assertEqual(event["calendar"], self.calendar_1.id)
            self.assertTrue(event["is_recurring"])
            self.assertFalse(event["is_all_day"])
            self.assertIsNone(event["start_date"])
            self.assertIsNone(event["end_date"])

    def test_weekly_recurrence_with_until(self):
        params = {
            "start": date(2027, 4, 1).isoformat(),
            "end": date(2027, 5, 1).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        self.assertEqual(len(response.data), 8)

        occurrences = [
            event for event in response.data
            if event["id"] == self.events["event_26"].id
        ]

        expected_starts = [
            "2027-04-01T18:00:00-04:00",
            "2027-04-08T18:00:00-04:00",
            "2027-04-15T18:00:00-04:00",
            "2027-04-22T18:00:00-04:00"
        ]

        self.assertEqual(
            [event["start"] for event in occurrences],
            expected_starts,
        )

        expected_ends = [
            "2027-04-01T19:00:00-04:00",
            "2027-04-08T19:00:00-04:00",
            "2027-04-15T19:00:00-04:00",
            "2027-04-22T19:00:00-04:00"
        ]


        self.assertEqual(
            [event["end"] for event in occurrences],
            expected_ends,
        )

        expected_recurrence_ids = [
            "2027-04-01T22:00:00+00:00",
            "2027-04-08T22:00:00+00:00",
            "2027-04-15T22:00:00+00:00",
            "2027-04-22T22:00:00+00:00",
        ]

        self.assertEqual(
            [event["recurrence_id"] for event in occurrences],
            expected_recurrence_ids,
        )

        for event in occurrences:
            self.assertEqual(event["calendar"], self.calendar_1.id)
            self.assertTrue(event["is_recurring"])
            self.assertFalse(event["is_all_day"])
            self.assertIsNone(event["start_date"])
            self.assertIsNone(event["end_date"])

    def test_weekly_with_suppression(self):
        pass