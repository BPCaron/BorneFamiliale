from datetime import datetime

import recurring_ical_events
from icalendar import Calendar as ICalendar

from calendars.models import Event

from .ical_parser import parse_ical_component


def expand_event(event: Event, range_start: datetime, range_end: datetime):
    """
    Calcule les occurrences d'une série dans une période.

    Le raw_data contient la règle, les dates exclues et les occurrences
    modifiées : la bibliothèque les applique toutes. Le résultat est une liste
    de dictionnaires pour EventOccurrenceSerializer ; rien n'est enregistré.
    """
    ical = ICalendar.from_ical(event.raw_data)
    recurring_events = recurring_ical_events.of(ical).between(range_start, range_end)

    formatted_events = []

    for recurring_event in recurring_events:
        parsed_component = parse_ical_component(recurring_event)
        formatted_event = {
            # ** recopie toutes les clés du dictionnaire commun.
            **parsed_component,
            # Toutes les occurrences ont donc le même id. L'interface les
            # distingue avec recurrence_id.
            "id": event.id,
            "calendar": event.calendar_id,
            "is_recurring": True,
        }
        formatted_events.append(formatted_event)

    return formatted_events
