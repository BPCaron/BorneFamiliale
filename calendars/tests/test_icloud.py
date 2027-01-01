from datetime import UTC, date, datetime
from types import SimpleNamespace
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.test import TestCase, override_settings

from calendars.models import CalendarCredentialName, CalendarProvider
from calendars.services.icloud import ICLOUD_CALDAV_URL, get_client, get_events

from .helpers import build_ical, create_calendar_account, create_calendars, dt

REMOTE_URL = "https://example.com/calendars/1/event.ics"


@override_settings(CALENDAR_ENCRYPTION_KEY=Fernet.generate_key().decode())
class ICloudTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.account = create_calendar_account()

        cls.calendar_1, cls.calendar_2, cls.calendar_3 = create_calendars(cls.account)

    def test_get_events_without_date_restriction(self):
        with patch("calendars.services.icloud.get_client") as mock_get_client:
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

    def test_get_client_uses_account_credentials(self):
        account_2 = create_calendar_account(
            email="marie@example.com",
            provider=CalendarProvider.ICLOUD,
        )

        accounts = [
            (self.account, "secret-bruno"),
            (account_2, "secret-marie"),
        ]

        for account, password in accounts:
            account.set_credential(
                CalendarCredentialName.PASSWORD,
                password,
            )

        for account, password in accounts:
            with self.subTest(account=account.email):
                with patch("calendars.services.icloud.caldav.get_davclient") as mock_get_davclient:
                    client = get_client(account)

                mock_get_davclient.assert_called_once_with(
                    url=ICLOUD_CALDAV_URL,
                    username=account.email,
                    password=password,
                    features="icloud",
                )

                self.assertIs(client, mock_get_davclient.return_value)

    def test_get_client_without_credential(self):
        with patch("calendars.services.icloud.caldav.get_davclient") as mock_get_davclient:
            with self.assertRaisesMessage(
                ValueError,
                "est absent",
            ):
                get_client(self.account)

        mock_get_davclient.assert_not_called()

    def test_get_client_rejects_other_provider(self):
        google_account = create_calendar_account(
            email="google@example.com",
            provider=CalendarProvider.GOOGLE,
        )

        google_account.set_credential(
            CalendarCredentialName.PASSWORD,
            "secret-google",
        )

        with patch("calendars.services.icloud.caldav.get_davclient") as mock_get_davclient:
            with self.assertRaisesMessage(
                ValueError,
                "Le fournisseur doit être iCloud.",
            ):
                get_client(google_account)

        mock_get_davclient.assert_not_called()


class ICloudEventsTest(TestCase):
    """
    Tests de caractérisation : ils documentent le comportement de
    get_events() et doivent passer sans changement après la refactorisation.
    """

    maxDiff = None

    @classmethod
    def setUpTestData(cls):
        cls.calendar = create_calendars(create_calendar_account())[0]

    def fetch_events(self, raw_data, etag="etag-1"):
        resource = SimpleNamespace(data=raw_data, url=REMOTE_URL, etag=etag)

        with patch("calendars.services.icloud.get_client") as mock_get_client:
            mock_client = mock_get_client.return_value.__enter__.return_value
            mock_calendar = mock_client.principal.return_value.calendar
            mock_calendar.return_value.search.return_value = [resource]

            return get_events(self.calendar)

    def test_get_events_timed_event(self):
        raw_data = build_ical("""
            UID:souper
            SUMMARY:Souper de famille
            LOCATION:Maison
            DESCRIPTION:Apporter le dessert
            DTSTART;TZID=America/Toronto:20270112T180000
            DTEND;TZID=America/Toronto:20270112T200000
        """)

        self.assertEqual(
            self.fetch_events(raw_data),
            [
                {
                    "uid": "souper",
                    "title": "Souper de famille",
                    "location": "Maison",
                    "description": "Apporter le dessert",
                    "start": dt(2027, 1, 12, 18),
                    "start_date": None,
                    "end": dt(2027, 1, 12, 20),
                    "end_date": None,
                    "is_all_day": False,
                    "rrule": "",
                    "recurrence_id": "",
                    "remote_url": REMOTE_URL,
                    "raw_data": raw_data,
                    "etag": "etag-1",
                    "is_recurring": False,
                }
            ],
        )

    def test_get_events_all_day_event(self):
        raw_data = build_ical("""
            UID:relache
            SUMMARY:Semaine de relâche
            DTSTART;VALUE=DATE:20270301
            DTEND;VALUE=DATE:20270306
        """)

        [event] = self.fetch_events(raw_data)

        self.assertTrue(event["is_all_day"])
        self.assertEqual(event["title"], "Semaine de relâche")
        self.assertEqual(event["start_date"], date(2027, 3, 1))
        # DTEND est exclusif : le dernier jour affiché est le 5 mars.
        self.assertEqual(event["end_date"], date(2027, 3, 6))
        self.assertIsNone(event["start"])
        self.assertIsNone(event["end"])

    def test_get_events_with_duration(self):
        # Une ressource par UID, comme le fait iCloud.
        [timed] = self.fetch_events(
            build_ical("""
            UID:avec-heures
            DTSTART;TZID=America/Toronto:20270112T180000
            DURATION:PT1H30M
        """)
        )
        [all_day] = self.fetch_events(
            build_ical("""
            UID:journee-entiere
            DTSTART;VALUE=DATE:20270112
            DURATION:P2D
        """)
        )

        self.assertEqual(timed["end"], dt(2027, 1, 12, 19, 30))
        self.assertIsNone(timed["end_date"])

        self.assertEqual(all_day["end_date"], date(2027, 1, 14))
        self.assertIsNone(all_day["end"])

    def test_get_events_recurring_with_exception(self):
        raw_data = build_ical(
            """
            UID:piano
            SUMMARY:Cours de piano
            DTSTART;TZID=America/Toronto:20270112T180000
            DTEND;TZID=America/Toronto:20270112T190000
            RRULE:FREQ=WEEKLY;COUNT=4
            """,
            """
            UID:piano
            RECURRENCE-ID;TZID=America/Toronto:20270119T180000
            SUMMARY:Cours de piano déplacé
            DTSTART;TZID=America/Toronto:20270120T170000
            DTEND;TZID=America/Toronto:20270120T180000
            """,
        )

        series, exception = self.fetch_events(raw_data)

        self.assertTrue(series["is_recurring"])
        self.assertEqual(series["rrule"], "FREQ=WEEKLY;COUNT=4")
        self.assertEqual(series["recurrence_id"], "")
        self.assertEqual(series["title"], "Cours de piano")
        self.assertEqual(series["start"], dt(2027, 1, 12, 18))

        self.assertFalse(exception["is_recurring"])
        self.assertEqual(exception["rrule"], "")
        # L'heure d'origine de l'occurrence, normalisée en UTC.
        self.assertEqual(
            exception["recurrence_id"],
            datetime(2027, 1, 19, 23, tzinfo=UTC).isoformat(),
        )
        self.assertEqual(exception["title"], "Cours de piano déplacé")
        self.assertEqual(exception["start"], dt(2027, 1, 20, 17))
        self.assertEqual(exception["end"], dt(2027, 1, 20, 18))

        # La vue et le moteur de récurrences s'appuient sur ces valeurs
        # communes pour associer l'exception à sa série.
        for event in (series, exception):
            self.assertEqual(event["uid"], "piano")
            self.assertEqual(event["remote_url"], REMOTE_URL)
            self.assertEqual(event["raw_data"], raw_data)
            self.assertEqual(event["etag"], "etag-1")

    def test_get_events_missing_optional_fields(self):
        [timed] = self.fetch_events(
            build_ical("""
            UID:avec-heures
            DTSTART;TZID=America/Toronto:20270112T180000
        """),
            etag=None,
        )
        [all_day] = self.fetch_events(
            build_ical("""
            UID:journee-entiere
            DTSTART;VALUE=DATE:20270112
        """),
            etag=None,
        )

        for event in (timed, all_day):
            with self.subTest(uid=event["uid"]):
                self.assertEqual(event["title"], "")
                self.assertEqual(event["location"], "")
                self.assertEqual(event["description"], "")
                self.assertEqual(event["rrule"], "")
                self.assertEqual(event["recurrence_id"], "")
                self.assertEqual(event["etag"], "")
                self.assertFalse(event["is_recurring"])

        # Sans fin ni durée : un instant, ou une seule journée.
        self.assertEqual(timed["end"], timed["start"])
        self.assertEqual(all_day["end_date"], date(2027, 1, 13))

    def test_get_events_with_rdate(self):
        raw_data = build_ical("""
            UID:vaccins
            SUMMARY:Rendez-vous
            DTSTART;TZID=America/Toronto:20270112T090000
            DTEND;TZID=America/Toronto:20270112T093000
            RDATE;TZID=America/Toronto:20270209T090000,20270316T090000
        """)

        # Une seule ligne : les autres dates restent dans raw_data et sont
        # déployées par le moteur de récurrences.
        [event] = self.fetch_events(raw_data)

        self.assertTrue(event["is_recurring"])
        self.assertEqual(event["rrule"], "")
        self.assertEqual(event["recurrence_id"], "")
        self.assertEqual(event["start"], dt(2027, 1, 12, 9))
        self.assertEqual(event["raw_data"], raw_data)
