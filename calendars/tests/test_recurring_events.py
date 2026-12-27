from datetime import date

from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from icalendar import Calendar as ICalendar

from .helpers import (
    create_calendars,
    create_events,
    create_recurring_events,
)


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

    def test_weekly_recurrence_with_exdate(self):
        params = {
            "start": date(2027, 5, 1).isoformat(),
            "end": date(2027, 6, 1).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        self.assertEqual(len(response.data), 9)

        occurrences = [
            event for event in response.data
            if event["id"] == self.events["event_27"].id
        ]

        self.assertEqual(len(occurrences), 4)

        expected_starts = [
            "2027-05-03T16:00:00-04:00",
            "2027-05-10T16:00:00-04:00",
            "2027-05-24T16:00:00-04:00",
            "2027-05-31T16:00:00-04:00"
        ]

        self.assertEqual(
            [event["start"] for event in occurrences],
            expected_starts,
        )

        expected_ends = [
            "2027-05-03T17:00:00-04:00",
            "2027-05-10T17:00:00-04:00",
            "2027-05-24T17:00:00-04:00",
            "2027-05-31T17:00:00-04:00"
        ]


        self.assertEqual(
            [event["end"] for event in occurrences],
            expected_ends,
        )

        expected_recurrence_ids = [
            "2027-05-03T20:00:00+00:00",
            "2027-05-10T20:00:00+00:00",
            "2027-05-24T20:00:00+00:00",
            "2027-05-31T20:00:00+00:00"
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


    def test_moved_recurrence(self):
        params = {
            "start": date(2027, 6, 1).isoformat(),
            "end": date(2027, 7, 1).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        occurrences = [
            event for event in response.data
            if event["id"] == self.events["event_28"].id
        ]

        self.assertEqual(len(response.data), 12)
        self.assertEqual(len(occurrences), 4)


        expected_starts = [
            "2027-06-07T18:00:00-04:00",
            "2027-06-15T19:00:00-04:00",
            "2027-06-21T18:00:00-04:00",
            "2027-06-28T18:00:00-04:00"
        ]

        self.assertEqual(
            [event["start"] for event in occurrences],
            expected_starts,
        )

        expected_ends = [
            "2027-06-07T19:00:00-04:00",
            "2027-06-15T20:00:00-04:00",
            "2027-06-21T19:00:00-04:00",
            "2027-06-28T19:00:00-04:00"
        ]

        self.assertEqual(
            [event["end"] for event in occurrences],
            expected_ends,
        )

        expected_recurrence_ids = [
            "2027-06-07T22:00:00+00:00",
            "2027-06-14T22:00:00+00:00",
            "2027-06-21T22:00:00+00:00",
            "2027-06-28T22:00:00+00:00"
        ]

        self.assertEqual(
            [event["recurrence_id"] for event in occurrences],
            expected_recurrence_ids,
        )

        self.assertEqual(
            [event["title"] for event in occurrences],
            ["Soccer", "Soccer déplacé", "Soccer", "Soccer"],
        )

        for event in occurrences:
            self.assertEqual(event["calendar"], self.calendar_1.id)
            self.assertTrue(event["is_recurring"])
            self.assertFalse(event["is_all_day"])
            self.assertIsNone(event["start_date"])
            self.assertIsNone(event["end_date"])


    def test_orphan_recurrence(self):
        master_id = self.events["event_28"].id
        self.events["event_28"].delete()

        params = {
            "start": date(2027, 6, 1).isoformat(),
            "end": date(2027, 7, 1).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        occurrences = [
            event for event in response.data
            if event["id"] == master_id
        ]

        self.assertEqual(len(response.data), 12)
        self.assertEqual(len(occurrences), 0)

        occurrences_2 = [
            event for event in response.data
            if event["id"] == self.events["event_28_exception"].id
        ]

        self.assertEqual(len(occurrences_2), 4)

        expected_starts = [
            "2027-06-07T18:00:00-04:00",
            "2027-06-15T19:00:00-04:00",
            "2027-06-21T18:00:00-04:00",
            "2027-06-28T18:00:00-04:00",
        ]

        self.assertEqual(
            [event["start"] for event in occurrences_2],
            expected_starts,
        )

        expected_recurrence_ids = [
            "2027-06-07T22:00:00+00:00",
            "2027-06-14T22:00:00+00:00",
            "2027-06-21T22:00:00+00:00",
            "2027-06-28T22:00:00+00:00"
        ]

        self.assertEqual(
            [event["recurrence_id"] for event in occurrences_2],
            expected_recurrence_ids,
        )

    def test_orphan_recurrence_without_master(self):
        # 1. Supprimer le maître de SQLite
        self.events["event_28"].delete()

        # 2. Récupérer l'exception
        exception = self.events["event_28_exception"]

        # 3. Convertir le raw_data en objet iCalendar
        ical = ICalendar.from_ical(exception.raw_data)

        # 4. Supprimer le VEVENT maître du document iCalendar
        for component in ical.subcomponents[:]:
            if (
                    component.name == "VEVENT"
                    and component.get("RECURRENCE-ID") is None
            ):
                ical.subcomponents.remove(component)

        # 5. Sauvegarder le document modifié dans SQLite
        exception.raw_data = ical.to_ical().decode("utf-8")
        exception.save(update_fields=["raw_data"])

        params = {
            "start": date(2027, 6, 1).isoformat(),
            "end": date(2027, 7, 1).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 9)

        occurrences = [
            event for event in response.data
            if event["id"] == exception.id
        ]

        self.assertEqual(len(occurrences), 1)

        self.assertEqual(occurrences[0]["calendar"], self.calendar_1.id)
        self.assertEqual(occurrences[0]["start"], "2027-06-15T19:00:00-04:00")
        self.assertEqual(occurrences[0]["end"], "2027-06-15T20:00:00-04:00")
        self.assertEqual(occurrences[0]["recurrence_id"], "2027-06-14T22:00:00+00:00")
        self.assertEqual(occurrences[0]["title"], "Soccer déplacé")
        self.assertTrue(occurrences[0]["is_recurring"])
        self.assertFalse(occurrences[0]["is_all_day"])
        self.assertIsNone(occurrences[0]["start_date"])
        self.assertIsNone(occurrences[0]["end_date"])

    def test_recurring_events_in_inactive_calendar(self):
        self.calendar_1.is_active = False
        self.calendar_1.save(update_fields=["is_active"])

        params = {
            "start": date(2027, 6, 1).isoformat(),
            "end": date(2027, 7, 1).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])


        params["calendars"] = str(self.calendar_1.id)

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_filter_recurring_events_by_calendar(self):
        hockey = self.events["event_24"]
        hockey.calendar = self.calendar_2
        hockey.save(update_fields=["calendar"])

        params = {
            "start": date(2027, 6, 1).isoformat(),
            "end": date(2027, 7, 1).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        calendar_ids = {calendar["calendar"] for calendar in response.data}
        titles = {calendar["title"] for calendar in response.data}

        self.assertEqual(len(response.data), 12)
        self.assertEqual(calendar_ids, {self.calendar_1.id, self.calendar_2.id})
        self.assertEqual(titles, {"Hockey", "Cours de piano", "Soccer", "Soccer déplacé"})

        params_2 = {
            "calendars": str(self.calendar_1.id),
            "start": date(2027, 6, 1).isoformat(),
            "end": date(2027, 7, 1).isoformat(),
            "format": "json",
        }

        response_2 = self.client.get(self.url, params_2)

        self.assertEqual(response_2.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response_2.data, list)

        calendar_ids_2 = {calendar["calendar"] for calendar in response_2.data}
        titles_2 = {calendar["title"] for calendar in response_2.data}

        self.assertEqual(len(response_2.data), 8)
        self.assertEqual(calendar_ids_2, {self.calendar_1.id})
        self.assertEqual(titles_2, {"Cours de piano", "Soccer", "Soccer déplacé"})

        params_3 = {
            "calendars": str(self.calendar_2.id),
            "start": date(2027, 6, 1).isoformat(),
            "end": date(2027, 7, 1).isoformat(),
            "format": "json",
        }

        response_3 = self.client.get(self.url, params_3)

        self.assertEqual(response_3.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response_3.data, list)

        calendar_ids_3 = {calendar["calendar"] for calendar in response_3.data}
        titles_3 = {calendar["title"] for calendar in response_3.data}

        self.assertEqual(len(response_3.data), 4)
        self.assertEqual(calendar_ids_3, {self.calendar_2.id})
        self.assertEqual(titles_3, {"Hockey"})

        params_4 = {
            "calendars": str(self.calendar_3.id),
            "start": date(2027, 6, 1).isoformat(),
            "end": date(2027, 7, 1).isoformat(),
            "format": "json",
        }

        response_4 = self.client.get(self.url, params_4)

        self.assertEqual(response_4.status_code, status.HTTP_200_OK)
        self.assertEqual(response_4.data, [])

        params_5 = {
            "calendars": f"{self.calendar_1.id},{self.calendar_2.id}",
            "start": date(2027, 6, 1).isoformat(),
            "end": date(2027, 7, 1).isoformat(),
            "format": "json",
        }

        response_5 = self.client.get(self.url, params_5)
        self.assertEqual(response_5.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response_5.data, list)

        calendar_ids_5 = {calendar["calendar"] for calendar in response_5.data}
        titles_5 = {calendar["title"] for calendar in response_5.data}

        self.assertEqual(len(response_5.data), 12)
        self.assertEqual(calendar_ids_5, {self.calendar_1.id, self.calendar_2.id})
        self.assertEqual(titles_5, {"Hockey", "Cours de piano", "Soccer", "Soccer déplacé"})

    def test_recurrence_across_spring_dst(self):
        hockey = self.events["event_24"]
        params = {
            "start": date(2027, 3, 1).isoformat(),
            "end": date(2027, 4, 1).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        occurrences = [
            event for event in response.data
            if event["id"] == hockey.id
        ]

        self.assertEqual(len(occurrences), 5)

        expected_starts = [
            "2027-03-01T18:00:00-05:00",
            "2027-03-08T18:00:00-05:00",
            "2027-03-15T18:00:00-04:00",
            "2027-03-22T18:00:00-04:00",
            "2027-03-29T18:00:00-04:00"

        ]

        self.assertEqual(
            [event["start"] for event in occurrences],
            expected_starts,
        )

        expected_ends = [
            "2027-03-01T19:00:00-05:00",
            "2027-03-08T19:00:00-05:00",
            "2027-03-15T19:00:00-04:00",
            "2027-03-22T19:00:00-04:00",
            "2027-03-29T19:00:00-04:00"
        ]


        self.assertEqual(
            [event["end"] for event in occurrences],
            expected_ends,
        )

        expected_recurrence_ids = [
            "2027-03-01T23:00:00+00:00",
            "2027-03-08T23:00:00+00:00",
            "2027-03-15T22:00:00+00:00",
            "2027-03-22T22:00:00+00:00",
            "2027-03-29T22:00:00+00:00"
        ]

        self.assertEqual(
            [event["recurrence_id"] for event in occurrences],
            expected_recurrence_ids,
        )

    def test_recurrence_across_fall_dst(self):
        hockey = self.events["event_24"]
        params = {
            "start": date(2027, 11, 1).isoformat(),
            "end": date(2027, 12, 1).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        occurrences = [
            event for event in response.data
            if event["id"] == hockey.id
        ]

        self.assertEqual(len(occurrences), 5)

        expected_starts = [
            "2027-11-01T18:00:00-04:00",
            "2027-11-08T18:00:00-05:00",
            "2027-11-15T18:00:00-05:00",
            "2027-11-22T18:00:00-05:00",
            "2027-11-29T18:00:00-05:00"
        ]

        self.assertEqual(
            [event["start"] for event in occurrences],
            expected_starts,
        )

        expected_ends = [
            "2027-11-01T19:00:00-04:00",
            "2027-11-08T19:00:00-05:00",
            "2027-11-15T19:00:00-05:00",
            "2027-11-22T19:00:00-05:00",
            "2027-11-29T19:00:00-05:00"
        ]


        self.assertEqual(
            [event["end"] for event in occurrences],
            expected_ends,
        )

        expected_recurrence_ids = [
            "2027-11-01T22:00:00+00:00",
            "2027-11-08T23:00:00+00:00",
            "2027-11-15T23:00:00+00:00",
            "2027-11-22T23:00:00+00:00",
            "2027-11-29T23:00:00+00:00"
        ]

        self.assertEqual(
            [event["recurrence_id"] for event in occurrences],
            expected_recurrence_ids,
        )

    def test_mixed_events_sorted_chronologically(self):
        normal_events = create_events(
            self.calendar_1,
            self.calendar_2,
            self.calendar_3,
        )

        params = {
            "start": date(2027, 1, 10).isoformat(),
            "end": date(2027, 1, 17).isoformat(),
            "format": "json",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

        self.assertEqual(len(response.data), 12)

        all_events = {**normal_events, **self.events}

        answer_ids_list = [event["id"] for event in response.data]
        expected_ids_list = [
            all_events[f"event_{i}"].id
            for i in [7, 9, 14, 12, 17, 23, 1, 20, 4, 18, 8, 13]
        ]

        self.assertEqual(answer_ids_list, expected_ids_list)