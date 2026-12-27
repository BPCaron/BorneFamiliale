from datetime import date, datetime
from django.utils import timezone

from calendars.models import Calendar, Event


def dt(year, month, day, hour=0, minute=0):
    return timezone.make_aware(
        datetime(year, month, day, hour, minute)
    )

def create_calendars():
    calendar_1 = Calendar.objects.create(
        name="Test Calendar 1",
        remote_id="test-calendar-1",
        url="https://example.com/calendars/1/",
        components=["VEVENT"],
    )

    calendar_2 = Calendar.objects.create(
        name="Test Calendar 2",
        remote_id="test-calendar-2",
        url="https://example.com/calendars/2/",
        components=["VEVENT"],
    )

    calendar_3 = Calendar.objects.create(
        name="Test Calendar 3",
        remote_id="test-calendar-3",
        url="https://example.com/calendars/3/",
        components=["VEVENT"],
        is_active=False,
    )

    return calendar_1, calendar_2, calendar_3


def create_event(calendar, uid, title, **kwargs):
    return Event.objects.create(
        calendar=calendar,
        uid=uid,
        title=title,
        remote_url=f"https://example.com/{calendar.remote_id}/{uid}.ics",
        raw_data="",
        **kwargs
    )

def create_events(calendar_1, calendar_2, calendar_3):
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
        start=dt(2027, 1, 18 , 9, 50),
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