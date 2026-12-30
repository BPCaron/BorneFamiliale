import recurring_ical_events
from icalendar import Calendar as ICalendar
from calendars.models import Event
from datetime import datetime

from .ical_parser import parse_ical_component

def expand_event(event: Event, range_start: datetime, range_end: datetime):
    ical = ICalendar.from_ical(event.raw_data)
    recurring_events = recurring_ical_events.of(ical).between(range_start, range_end)

    formatted_events = []

    for recurring_event in recurring_events:
        parsed_component = parse_ical_component(recurring_event)
        formatted_event = {
            ** parsed_component,
            "id": event.id,
            "calendar": event.calendar_id,
            "is_recurring": True
        }
        formatted_events.append(formatted_event)

    return formatted_events