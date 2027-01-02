from datetime import date

from django.db import IntegrityError, transaction
from django.test import TestCase

from calendars.models import Calendar, Event, EventOccurrence

from .helpers import create_calendars, create_event, dt


class EventOccurrenceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.calendar_1, cls.calendar_2, _ = create_calendars()

        cls.event_1 = create_event(
            calendar=cls.calendar_1,
            uid="test-event-1",
            title="Journée entière dans la période",
            start_date=date(2027, 1, 12),
            end_date=date(2027, 1, 13),
            is_all_day=True,
        )

    def test_create_all_day_occurrence(self):
        event_occurrence = EventOccurrence.objects.create(
            calendar=self.calendar_1,
            event=self.event_1,
            title=self.event_1.title,
            remote_event_id=self.event_1.uid,
            start_date=self.event_1.start_date,
            end_date=self.event_1.end_date,
            is_all_day=True,
        )

        event_occurrence.refresh_from_db()

        self.assertIsNotNone(event_occurrence.pk)
        self.assertIsNotNone(event_occurrence.public_id)
        self.assertEqual(event_occurrence.event, self.event_1)
        self.assertEqual(event_occurrence.remote_event_id, self.event_1.uid)
        self.assertEqual(event_occurrence.title, self.event_1.title)
        self.assertEqual(event_occurrence.calendar, self.calendar_1)
        self.assertEqual(event_occurrence.start_date, self.event_1.start_date)
        self.assertEqual(event_occurrence.end_date, self.event_1.end_date)
        self.assertTrue(event_occurrence.is_all_day)
        self.assertFalse(event_occurrence.is_recurring)
        self.assertIsNone(event_occurrence.start)
        self.assertIsNone(event_occurrence.end)
        self.assertEqual(event_occurrence.remote_occurrence_id, "")

    def test_create_timed_occurrence_without_source(self):
        event_occurrence = EventOccurrence.objects.create(
            calendar=self.calendar_2,
            title="Rendez-vous Google",
            remote_event_id="google-event-123",
            start=dt(2027, 1, 12, 13, 00),
            end=dt(2027, 1, 12, 14, 00),
        )

        event_occurrence.refresh_from_db()

        parent_event = event_occurrence.event
        self.assertIsNone(parent_event)
        self.assertEqual(event_occurrence.calendar, self.calendar_2)
        self.assertEqual(event_occurrence.start, dt(2027, 1, 12, 13, 00))
        self.assertEqual(event_occurrence.end, dt(2027, 1, 12, 14, 00))
        self.assertIsNone(event_occurrence.start_date)
        self.assertIsNone(event_occurrence.end_date)
        self.assertFalse(event_occurrence.is_all_day)
        self.assertFalse(event_occurrence.is_recurring)
        self.assertEqual(event_occurrence.remote_occurrence_id, "")
        calendar_occurrence = self.calendar_2.occurrences.get(
            remote_event_id=event_occurrence.remote_event_id, remote_occurrence_id=""
        )
        self.assertEqual(calendar_occurrence, event_occurrence)

    def test_reject_occurrence_without_dates(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                EventOccurrence.objects.create(
                    calendar=self.calendar_2,
                    title="Rendez-vous Google",
                    remote_event_id="google-event-123",
                )

    def test_reject_timed_occurrence_without_end(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                EventOccurrence.objects.create(
                    calendar=self.calendar_2,
                    title="Rendez-vous Google",
                    remote_event_id="google-event-123",
                    start=dt(2027, 1, 12, 13, 00),
                )

    def test_reject_all_day_occurrence_without_end_date(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                EventOccurrence.objects.create(
                    calendar=self.calendar_2,
                    title="Rendez-vous Google",
                    remote_event_id="google-event-123",
                    is_all_day=True,
                    start_date=date(2027, 1, 12),
                )

    def test_reject_timed_occurrence_end_before_start(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                EventOccurrence.objects.create(
                    calendar=self.calendar_2,
                    title="Rendez-vous Google",
                    remote_event_id="google-event-123",
                    start=dt(2027, 1, 12, 14, 00),
                    end=dt(2027, 1, 12, 13, 00),
                )

    def test_reject_all_day_occurrence_same_dates(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                EventOccurrence.objects.create(
                    calendar=self.calendar_2,
                    title="Rendez-vous Google",
                    remote_event_id="google-event-123",
                    is_all_day=True,
                    start_date=date(2027, 1, 12),
                    end_date=date(2027, 1, 12),
                )

    def test_allow_zero_duration_timed_occurrence(self):
        event_occurrence = EventOccurrence.objects.create(
            calendar=self.calendar_2,
            title="Rendez-vous Google",
            remote_event_id="google-event-123",
            start=dt(2027, 1, 12, 13, 00),
            end=dt(2027, 1, 12, 13, 00),
        )
        event_occurrence.refresh_from_db()

        self.assertIsNotNone(event_occurrence.pk)
        self.assertEqual(event_occurrence.start, event_occurrence.end)

    def test_reject_duplicate_occurrence(self):
        self.assertEqual(self.calendar_2.occurrences.all().count(), 0)
        event_occurrence = EventOccurrence.objects.create(
            calendar=self.calendar_2,
            title="Rendez-vous Google",
            remote_event_id="google-event-123",
            start=dt(2027, 1, 12, 13, 00),
            end=dt(2027, 1, 12, 14, 00),
        )
        self.assertEqual(self.calendar_2.occurrences.all().count(), 1)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                EventOccurrence.objects.create(
                    calendar=self.calendar_2,
                    title="Rendez-vous Google",
                    remote_event_id="google-event-123",
                    start=dt(2027, 1, 12, 13, 00),
                    end=dt(2027, 1, 12, 14, 00),
                )

        self.assertEqual(self.calendar_2.occurrences.all().count(), 1)
        self.assertEqual(self.calendar_2.occurrences.first(), event_occurrence)

    def test_allow_same_occurrence_in_different_calendars(self):
        event_occurrence = EventOccurrence.objects.create(
            calendar=self.calendar_2,
            title="Rendez-vous Google",
            remote_event_id="google-event-123",
            start=dt(2027, 1, 12, 13, 00),
            end=dt(2027, 1, 12, 14, 00),
        )

        event_occurrence_2 = EventOccurrence.objects.create(
            calendar=self.calendar_1,
            title="Rendez-vous Google",
            remote_event_id="google-event-123",
            start=dt(2027, 1, 19, 13, 00),
            end=dt(2027, 1, 19, 14, 00),
        )

        self.assertEqual(event_occurrence.title, event_occurrence_2.title)
        self.assertEqual(event_occurrence.remote_event_id, event_occurrence_2.remote_event_id)
        self.assertEqual(
            event_occurrence.remote_occurrence_id, event_occurrence_2.remote_occurrence_id
        )
        self.assertNotEqual(event_occurrence.calendar, event_occurrence_2.calendar)
        self.assertNotEqual(event_occurrence.pk, event_occurrence_2.pk)
        self.assertNotEqual(event_occurrence.public_id, event_occurrence_2.public_id)

    def test_allow_different_occurrences_of_same_event(self):
        event_occurrence = EventOccurrence.objects.create(
            calendar=self.calendar_2,
            title="Rendez-vous Google",
            remote_event_id="google-event-123",
            start=dt(2027, 1, 12, 13, 00),
            end=dt(2027, 1, 12, 14, 00),
            remote_occurrence_id="occurrence_1",
        )

        event_occurrence_2 = EventOccurrence.objects.create(
            calendar=self.calendar_2,
            title="Rendez-vous Google",
            remote_event_id="google-event-123",
            start=dt(2027, 1, 19, 13, 00),
            end=dt(2027, 1, 19, 14, 00),
            remote_occurrence_id="occurrence_2",
        )

        self.assertEqual(event_occurrence.title, event_occurrence_2.title)
        self.assertEqual(event_occurrence.remote_event_id, event_occurrence_2.remote_event_id)
        self.assertNotEqual(
            event_occurrence.remote_occurrence_id, event_occurrence_2.remote_occurrence_id
        )
        self.assertEqual(event_occurrence.calendar, event_occurrence_2.calendar)
        self.assertNotEqual(event_occurrence.pk, event_occurrence_2.pk)
        self.assertNotEqual(event_occurrence.public_id, event_occurrence_2.public_id)
        self.assertTrue(event_occurrence.is_recurring)
        self.assertTrue(event_occurrence_2.is_recurring)
        self.assertEqual(event_occurrence.remote_occurrence_id, "occurrence_1")
        self.assertEqual(event_occurrence_2.remote_occurrence_id, "occurrence_2")
        self.assertEqual(event_occurrence.start, dt(2027, 1, 12, 13, 00))
        self.assertEqual(event_occurrence.end, dt(2027, 1, 12, 14, 00))
        self.assertEqual(event_occurrence_2.start, dt(2027, 1, 19, 13, 00))
        self.assertEqual(event_occurrence_2.end, dt(2027, 1, 19, 14, 00))
        self.assertEqual(
            self.calendar_2.occurrences.filter(
                remote_event_id=event_occurrence.remote_event_id
            ).count(),
            2,
        )

    def test_delete_event_cascades_to_occurrences(self):
        event_occurrence_1 = EventOccurrence.objects.create(
            calendar=self.calendar_1,
            event=self.event_1,
            title=self.event_1.title,
            remote_event_id=self.event_1.uid,
            start=dt(2027, 1, 12, 13, 00),
            end=dt(2027, 1, 12, 14, 00),
            remote_occurrence_id="occurrence_1",
        )

        event_occurrence_2 = EventOccurrence.objects.create(
            calendar=self.calendar_1,
            event=self.event_1,
            title=self.event_1.title,
            remote_event_id=self.event_1.uid,
            start=dt(2027, 1, 19, 13, 00),
            end=dt(2027, 1, 19, 14, 00),
            remote_occurrence_id="occurrence_2",
        )

        event_occurrence_3 = EventOccurrence.objects.create(
            calendar=self.calendar_1,
            title="Test",
            remote_event_id="test_event_123",
            start=dt(2027, 1, 18, 13, 00),
            end=dt(2027, 1, 18, 14, 00),
            remote_occurrence_id="occurrence_3",
        )

        occurrence_count_before_delete = EventOccurrence.objects.all().count()
        self.assertEqual(occurrence_count_before_delete, 3)
        event_1_id = self.event_1.id
        self.event_1.delete()
        occurrence_count_after_delete = EventOccurrence.objects.all().count()
        self.assertEqual(occurrence_count_after_delete, 1)
        self.assertTrue(Calendar.objects.filter(pk=self.calendar_1.id).exists())
        self.assertFalse(Event.objects.filter(pk=event_1_id).exists())
        self.assertFalse(EventOccurrence.objects.filter(pk=event_occurrence_1.id).exists())
        self.assertFalse(EventOccurrence.objects.filter(pk=event_occurrence_2.id).exists())
        self.assertTrue(EventOccurrence.objects.filter(pk=event_occurrence_3.id).exists())

    def test_delete_calendar_cascades_to_occurrences(self):
        event_occurrence_1 = EventOccurrence.objects.create(
            calendar=self.calendar_1,
            event=self.event_1,
            title=self.event_1.title,
            remote_event_id=self.event_1.uid,
            start=dt(2027, 1, 12, 13, 00),
            end=dt(2027, 1, 12, 14, 00),
            remote_occurrence_id="occurrence_1",
        )

        event_occurrence_2 = EventOccurrence.objects.create(
            calendar=self.calendar_1,
            title="Test",
            remote_event_id="test_event_123",
            start=dt(2027, 1, 18, 13, 00),
            end=dt(2027, 1, 18, 14, 00),
            remote_occurrence_id="occurrence_2",
        )

        event_occurrence_3 = EventOccurrence.objects.create(
            calendar=self.calendar_2,
            title="Test",
            remote_event_id="test_event_1233",
            start=dt(2027, 1, 19, 13, 00),
            end=dt(2027, 1, 19, 14, 00),
            remote_occurrence_id="occurrence_3",
        )

        occurrence_count_before_delete = EventOccurrence.objects.all().count()
        self.assertEqual(occurrence_count_before_delete, 3)
        calendar_1_id = self.calendar_1.id
        self.calendar_1.delete()
        occurrence_count_after_delete = EventOccurrence.objects.all().count()
        self.assertEqual(occurrence_count_after_delete, 1)
        self.assertFalse(Calendar.objects.filter(pk=calendar_1_id).exists())
        self.assertFalse(Event.objects.filter(pk=self.event_1.id).exists())
        self.assertFalse(EventOccurrence.objects.filter(pk=event_occurrence_1.id).exists())
        self.assertFalse(EventOccurrence.objects.filter(pk=event_occurrence_2.id).exists())
        self.assertTrue(EventOccurrence.objects.filter(pk=event_occurrence_3.id).exists())
