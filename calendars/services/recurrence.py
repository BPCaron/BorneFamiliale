import recurring_ical_events
from icalendar import Calendar as ICalendar
from calendars.models import Event
from datetime import datetime

from .ical_utils import is_all_day_event, get_event_end, normalize_recurrence_id

def expand_event(event: Event, range_start: datetime, range_end: datetime):
    ical = ICalendar.from_ical(event.raw_data)
    recurring_events = recurring_ical_events.of(ical).between(range_start, range_end)

    formatted_events = []

    for recurring_event in recurring_events:
        start = recurring_event.decoded("DTSTART")
        end = recurring_event.decoded("DTEND", None)
        duration = recurring_event.decoded("DURATION", None)
        is_all_day = is_all_day_event(start)
        end = get_event_end(start, end, duration, is_all_day)
        recurrence_id = recurring_event.decoded("RECURRENCE-ID", None)

        recurrence_id = normalize_recurrence_id(recurrence_id)

        formatted_event = {
            'id': event.id,
            'calendar': event.calendar_id,
            'title': str(recurring_event.get("SUMMARY", "")),
            'location': str(recurring_event.get("LOCATION", "")),
            'description': str(recurring_event.get("DESCRIPTION", "")),
            'start': None if is_all_day else start,
            'start_date': start if is_all_day else None,
            'end': None if is_all_day else end,
            'end_date': end if is_all_day else None,
            'is_all_day': is_all_day,
            'is_recurring': True,
            'recurrence_id': recurrence_id,
        }
        formatted_events.append(formatted_event)

    return formatted_events