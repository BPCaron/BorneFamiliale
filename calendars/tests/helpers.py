from datetime import UTC, date, datetime

from django.contrib.auth import get_user_model
from django.utils import timezone
from icalendar import Calendar as ICalendar
from icalendar import Event as IEvent

from calendars.models import (
    Calendar,
    CalendarAccount,
    CalendarProvider,
    Event,
)

User = get_user_model()


def dt(year, month, day, hour=0, minute=0):
    """Date et heure de Toronto, avec fuseau."""
    return timezone.make_aware(datetime(year, month, day, hour, minute))


def create_calendar_account(
    user=None,
    provider=CalendarProvider.ICLOUD,
    email="calendar-test@example.com",
):
    """Crée un compte, et son utilisateur s'il n'est pas fourni."""
    if user is None:
        user = User.objects.create_user(
            email=email,
            password=None,
        )

    return CalendarAccount.objects.create(
        user=user,
        provider=provider,
        email=email,
    )


def create_calendars(account=None):
    """Crée trois calendriers : les deux premiers actifs, le dernier inactif."""
    if account is None:
        account = create_calendar_account()

    calendar_1 = Calendar.objects.create(
        name="Test Calendar 1",
        remote_id="test-calendars-1",
        url="https://example.com/calendars/1/",
        components=["VEVENT"],
        calendar_account=account,
    )

    calendar_2 = Calendar.objects.create(
        name="Test Calendar 2",
        display_name="Calendrier personnel",
        remote_id="test-calendars-2",
        url="https://example.com/calendars/2/",
        components=["VEVENT"],
        calendar_account=account,
    )

    calendar_3 = Calendar.objects.create(
        name="Test Calendar 3",
        remote_id="test-calendars-3",
        url="https://example.com/calendars/3/",
        components=["VEVENT"],
        calendar_account=account,
        is_active=False,
    )

    return calendar_1, calendar_2, calendar_3


def create_event(calendar, uid, title, raw_data="", **kwargs):
    temporal_fields = {
        "start",
        "end",
        "start_date",
        "end_date",
        "is_all_day",
    }

    if temporal_fields.isdisjoint(kwargs):
        kwargs.update(
            {
                "start": dt(2027, 1, 12, 13, 0),
                "end": dt(2027, 1, 12, 14, 0),
            }
        )

    return Event.objects.create(
        calendar=calendar,
        uid=uid,
        title=title,
        remote_url=f"https://example.com/{calendar.remote_id}/{uid}.ics",
        raw_data=raw_data,
        **kwargs,
    )


def create_events(calendar_1, calendar_2, calendar_3):
    """Crée des événements simples autour de la période du 10 au 17 janvier 2027."""
    event_1 = create_event(
        calendar=calendar_1,
        uid="test-event-1",
        title="Journée entière dans la période",
        start_date=date(2027, 1, 12),
        end_date=date(2027, 1, 13),
        is_all_day=True,
    )

    event_2 = create_event(
        calendar=calendar_2,
        uid="test-event-2",
        title="Journée entière avant la période",
        start_date=date(2027, 1, 8),
        end_date=date(2027, 1, 9),
        is_all_day=True,
    )

    event_3 = create_event(
        calendar=calendar_2,
        uid="test-event-3",
        title="Journée entière après la période",
        start_date=date(2027, 1, 18),
        end_date=date(2027, 1, 19),
        is_all_day=True,
    )

    event_4 = create_event(
        calendar=calendar_1,
        uid="test-event-4",
        title="Horaire dans la période",
        start=dt(2027, 1, 12, 13, 0),
        end=dt(2027, 1, 12, 14, 0),
    )

    event_5 = create_event(
        calendar=calendar_2,
        uid="test-event-5",
        title="Horaire avant la période",
        start=dt(2027, 1, 8, 11, 15),
        end=dt(2027, 1, 9, 13, 0),
    )

    event_6 = create_event(
        calendar=calendar_2,
        uid="test-event-6",
        title="Horaire après la période",
        start=dt(2027, 1, 18, 9, 50),
        end=dt(2027, 1, 19, 10, 20),
    )

    event_7 = create_event(
        calendar=calendar_1,
        uid="test-event-7",
        title="Journée entière chevauchant le début",
        start_date=date(2027, 1, 8),
        end_date=date(2027, 1, 11),
        is_all_day=True,
    )

    event_8 = create_event(
        calendar=calendar_1,
        uid="test-event-8",
        title="Journée entière chevauchant la fin",
        start_date=date(2027, 1, 16),
        end_date=date(2027, 1, 19),
        is_all_day=True,
    )

    event_9 = create_event(
        calendar=calendar_1,
        uid="test-event-9",
        title="Journée entière englobant la période",
        start_date=date(2027, 1, 8),
        end_date=date(2027, 1, 20),
        is_all_day=True,
    )

    event_10 = create_event(
        calendar=calendar_1,
        uid="test-event-10",
        title="Journée entière terminant au début de la période",
        start_date=date(2027, 1, 9),
        end_date=date(2027, 1, 10),
        is_all_day=True,
    )

    event_11 = create_event(
        calendar=calendar_1,
        uid="test-event-11",
        title="Journée entière commençant à la fin de la période",
        start_date=date(2027, 1, 17),
        end_date=date(2027, 1, 18),
        is_all_day=True,
    )

    event_12 = create_event(
        calendar=calendar_1,
        uid="test-event-12",
        title="Horaire chevauchant le début",
        start=dt(2027, 1, 9, 22),
        end=dt(2027, 1, 10, 2),
    )

    event_13 = create_event(
        calendar=calendar_1,
        uid="test-event-13",
        title="Horaire chevauchant la fin",
        start=dt(2027, 1, 16, 22),
        end=dt(2027, 1, 17, 2),
    )

    event_14 = create_event(
        calendar=calendar_1,
        uid="test-event-14",
        title="Horaire englobant la période",
        start=dt(2027, 1, 8, 8),
        end=dt(2027, 1, 20, 16),
    )

    event_15 = create_event(
        calendar=calendar_1,
        uid="test-event-15",
        title="Horaire terminant au début de la période",
        start=dt(2027, 1, 9, 22),
        end=dt(2027, 1, 10),
    )

    event_16 = create_event(
        calendar=calendar_1,
        uid="test-event-16",
        title="Horaire commençant à la fin de la période",
        start=dt(2027, 1, 17),
        end=dt(2027, 1, 17, 2),
    )

    event_17 = create_event(
        calendar=calendar_1,
        uid="test-event-17",
        title="Durée nulle au début de la période",
        start=dt(2027, 1, 10),
        end=dt(2027, 1, 10),
    )

    event_18 = create_event(
        calendar=calendar_1,
        uid="test-event-18",
        title="Durée nulle dans la période",
        start=dt(2027, 1, 12, 15),
        end=dt(2027, 1, 12, 15),
    )

    event_19 = create_event(
        calendar=calendar_1,
        uid="test-event-19",
        title="Durée nulle à la fin de la période",
        start=dt(2027, 1, 17),
        end=dt(2027, 1, 17),
    )

    event_20 = create_event(
        calendar=calendar_2,
        uid="test-event-20",
        title="Horaire dans un autre calendrier actif",
        start=dt(2027, 1, 12, 10),
        end=dt(2027, 1, 12, 11),
    )

    event_21 = create_event(
        calendar=calendar_3,
        uid="test-event-21",
        title="Horaire dans un calendrier inactif",
        start=dt(2027, 1, 12, 10),
        end=dt(2027, 1, 12, 11),
    )

    event_22 = create_event(
        calendar=calendar_3,
        uid="test-event-22",
        title="Journée entière dans un calendrier inactif",
        start_date=date(2027, 1, 12),
        end_date=date(2027, 1, 13),
        is_all_day=True,
    )

    return {
        "event_1": event_1,
        "event_2": event_2,
        "event_3": event_3,
        "event_4": event_4,
        "event_5": event_5,
        "event_6": event_6,
        "event_7": event_7,
        "event_8": event_8,
        "event_9": event_9,
        "event_10": event_10,
        "event_11": event_11,
        "event_12": event_12,
        "event_13": event_13,
        "event_14": event_14,
        "event_15": event_15,
        "event_16": event_16,
        "event_17": event_17,
        "event_18": event_18,
        "event_19": event_19,
        "event_20": event_20,
        "event_21": event_21,
        "event_22": event_22,
    }


def create_ical_data(
    uid,
    title,
    start,
    end,
    rrule=None,
    exdates=None,
    exceptions=None,
):
    """
    Construit un texte iCalendar à partir d'objets Python.

    Pour écrire directement le texte des VEVENT, voir build_ical().
    """
    ical = ICalendar()
    ical.add("prodid", "-//BorneFamiliale Tests//FR")
    ical.add("version", "2.0")

    event = IEvent()
    event.add("uid", uid)
    event.add("summary", title)
    event.add("dtstart", start)
    event.add("dtend", end)
    event.add("dtstamp", timezone.now())

    if rrule is not None:
        event.add("rrule", rrule)

    if exdates is not None:
        for exdate in exdates:
            event.add("exdate", exdate)
    if exceptions is not None:
        for exception in exceptions:
            new_event = IEvent()
            new_event.add("uid", uid)
            new_event.add("summary", exception["title"])
            new_event.add("dtstart", exception["start"])
            new_event.add("dtend", exception["end"])
            new_event.add("dtstamp", timezone.now())
            new_event.add("recurrence-id", exception["recurrence_id"])
            ical.add_component(new_event)

    ical.add_component(event)

    return ical.to_ical().decode("utf-8")


def create_recurring_events(calendar_1, calendar_2, calendar_3):
    """
    Crée une série par cas : annuelle, hebdomadaire, COUNT, UNTIL, date exclue
    et occurrence déplacée.
    """
    event_23 = create_event(
        calendar=calendar_1,
        uid="test-event-23",
        title="Anniversaire",
        start_date=date(2020, 1, 12),
        end_date=date(2020, 1, 13),
        is_all_day=True,
        is_recurring=True,
        rrule="FREQ=YEARLY",
        raw_data=create_ical_data(
            uid="test-event-23",
            title="Anniversaire",
            start=date(2020, 1, 12),
            end=date(2020, 1, 13),
            rrule={"FREQ": "YEARLY"},
        ),
    )

    event_24 = create_event(
        calendar=calendar_1,
        uid="test-event-24",
        title="Hockey",
        start=dt(2027, 2, 1, 18),
        end=dt(2027, 2, 1, 19),
        is_recurring=True,
        rrule="FREQ=WEEKLY",
        raw_data=create_ical_data(
            uid="test-event-24",
            title="Hockey",
            start=dt(2027, 2, 1, 18),
            end=dt(2027, 2, 1, 19),
            rrule={"FREQ": "WEEKLY"},
        ),
    )

    event_25 = create_event(
        calendar=calendar_1,
        uid="test-event-25",
        title="Formation",
        start=dt(2027, 3, 1, 9),
        end=dt(2027, 3, 1, 10),
        is_recurring=True,
        rrule="FREQ=DAILY;COUNT=5",
        raw_data=create_ical_data(
            uid="test-event-25",
            title="Formation",
            start=dt(2027, 3, 1, 9),
            end=dt(2027, 3, 1, 10),
            rrule={"FREQ": "DAILY", "COUNT": 5},
        ),
    )

    event_26 = create_event(
        calendar=calendar_1,
        uid="test-event-26",
        title="Natation",
        start=dt(2027, 4, 1, 18),
        end=dt(2027, 4, 1, 19),
        is_recurring=True,
        rrule="FREQ=WEEKLY;UNTIL=20270422T220000Z",
        raw_data=create_ical_data(
            uid="test-event-26",
            title="Natation",
            start=dt(2027, 4, 1, 18),
            end=dt(2027, 4, 1, 19),
            rrule={
                "FREQ": "WEEKLY",
                "UNTIL": dt(2027, 4, 22, 18).astimezone(UTC),
            },
        ),
    )

    event_27 = create_event(
        calendar=calendar_1,
        uid="test-event-27",
        title="Cours de piano",
        start=dt(2027, 5, 3, 16),
        end=dt(2027, 5, 3, 17),
        is_recurring=True,
        rrule="FREQ=WEEKLY",
        raw_data=create_ical_data(
            uid="test-event-27",
            title="Cours de piano",
            start=dt(2027, 5, 3, 16),
            end=dt(2027, 5, 3, 17),
            rrule={"FREQ": "WEEKLY"},
            exdates=[dt(2027, 5, 17, 16)],
        ),
    )

    event_28 = create_event(
        calendar=calendar_1,
        uid="test-event-28",
        title="Soccer",
        start=dt(2027, 6, 7, 18),
        end=dt(2027, 6, 7, 19),
        is_recurring=True,
        rrule="FREQ=WEEKLY",
        raw_data=create_ical_data(
            uid="test-event-28",
            title="Soccer",
            start=dt(2027, 6, 7, 18),
            end=dt(2027, 6, 7, 19),
            rrule={"FREQ": "WEEKLY"},
            exceptions=[
                {
                    "recurrence_id": dt(2027, 6, 14, 18),
                    "start": dt(2027, 6, 15, 19),
                    "end": dt(2027, 6, 15, 20),
                    "title": "Soccer déplacé",
                }
            ],
        ),
    )

    event_28_exception = create_event(
        calendar=calendar_1,
        uid="test-event-28",
        title="Soccer déplacé",
        start=dt(2027, 6, 15, 19),
        end=dt(2027, 6, 15, 20),
        is_recurring=False,
        recurrence_id=dt(2027, 6, 14, 18).astimezone(UTC).isoformat(),
        raw_data=event_28.raw_data,
    )

    return {
        "event_23": event_23,
        "event_24": event_24,
        "event_25": event_25,
        "event_26": event_26,
        "event_27": event_27,
        "event_28": event_28,
        "event_28_exception": event_28_exception,
    }


def build_ical(*events):
    """Construit une ressource iCalendar à partir des lignes de VEVENT."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Tests//FR"]

    for event in events:
        lines += ["BEGIN:VEVENT", *event.strip().splitlines(), "END:VEVENT"]

    lines.append("END:VCALENDAR")
    return "\r\n".join(line.strip() for line in lines) + "\r\n"
