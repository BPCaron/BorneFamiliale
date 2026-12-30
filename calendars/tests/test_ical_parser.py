from django.test import SimpleTestCase

from calendars.services.ical_parser import parse_ical_resource
from .helpers import build_ical

REMOTE_URL = "https://example.com/event.ics"


class ICalParserTest(SimpleTestCase):

    def parse(self, raw_data):
        return parse_ical_resource(
            raw_data=raw_data,
            remote_url=REMOTE_URL,
            etag="etag-1",
        )

    def test_rejects_multiple_uids(self):
        raw_data = build_ical(
            """
            UID:piano
            DTSTART;TZID=America/Toronto:20270112T180000
            """,
            """
            UID:hockey
            DTSTART;TZID=America/Toronto:20270113T180000
            """,
        )

        with self.assertRaisesMessage(ValueError, "un seul UID"):
            self.parse(raw_data)

    def test_rejects_missing_uid(self):
        resources = {
            "absent": build_ical("""
                DTSTART;TZID=America/Toronto:20270112T180000
            """),
            "vide": build_ical("""
                UID:
                DTSTART;TZID=America/Toronto:20270112T180000
            """),
        }

        for case, raw_data in resources.items():
            with self.subTest(uid=case):
                with self.assertRaisesMessage(ValueError, "n'a pas d'UID"):
                    self.parse(raw_data)

    def test_accepts_series_with_exception(self):
        raw_data = build_ical(
            """
            UID:piano
            SUMMARY:Cours de piano
            DTSTART;TZID=America/Toronto:20270112T180000
            RRULE:FREQ=WEEKLY
            """,
            """
            UID:piano
            RECURRENCE-ID;TZID=America/Toronto:20270119T180000
            SUMMARY:Cours de piano déplacé
            DTSTART;TZID=America/Toronto:20270120T170000
            """,
        )

        events = self.parse(raw_data)

        # Un seul UID, mais deux événements, dans l'ordre du fichier.
        self.assertEqual(
            [event["title"] for event in events],
            ["Cours de piano", "Cours de piano déplacé"],
        )
        self.assertEqual({event["uid"] for event in events}, {"piano"})

    def test_resource_without_event(self):
        self.assertEqual(self.parse(build_ical()), [])
