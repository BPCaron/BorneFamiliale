from icalendar import Event as ICalEvent
from icalendar import Calendar as ICalendar

from .ical_utils import (
    is_all_day_event,
    get_event_end,
    normalize_recurrence_id,
)



# Interprétation des données iCalendar, commune à tous les fournisseurs.
#
#   parse_ical_resource    un fichier .ics      → liste d'événements
#   └ parse_ical_event     un VEVENT            → champs du modèle Event
#     └ parse_ical_component                    → partie commune, utilisée
#                                                 aussi par recurrence.py
#
# Ce module ne doit rien savoir d'iCloud, de Google ou d'un autre service.

def parse_ical_component(component: ICalEvent) -> dict:
    """Lit les champs communs à un événement et à une occurrence calculée."""
    # decoded() renvoie un objet Python (date, datetime, timedelta).
    start = component.decoded("DTSTART")
    end = component.decoded("DTEND", None)
    duration = component.decoded("DURATION", None)
    is_all_day = is_all_day_event(start)
    recurrence_id = component.decoded("RECURRENCE-ID", None)
    end = get_event_end(start, end, duration, is_all_day)


    return {
        'title': str(component.get("SUMMARY", "")),
        'location': str(component.get("LOCATION", "")),
        'description': str(component.get("DESCRIPTION", "")),
        'start': None if is_all_day else start,
        'start_date': start if is_all_day else None,
        'end': None if is_all_day else end,
        'end_date': end if is_all_day else None,
        'is_all_day': is_all_day,
        "recurrence_id": normalize_recurrence_id(recurrence_id),
    }


def parse_ical_event(
    component: ICalEvent,
    raw_data: str,
    remote_url: str,
    etag: str | None,
) -> dict:
    """
    Ajoute à parse_ical_component() les champs propres à l'enregistrement.

    Les clés du dictionnaire sont les champs du modèle Event : sync_events()
    les y copie directement.
    """
    rrule = component.get("RRULE")
    parsed_component = parse_ical_component(component)
    recurrence_id = parsed_component["recurrence_id"]

    # RRULE est une règle (« chaque mardi »), RDATE une liste de dates. Une
    # occurrence modifiée n'est pas elle-même une série.
    is_recurring = (
            recurrence_id == ""
            and (
                    rrule is not None
                    or component.get("RDATE") is not None
            )
    )

    return {
        **parsed_component,
        'uid': str(component.get("UID")),
        'rrule': rrule.to_ical().decode("utf-8") if rrule else '',
        'remote_url': remote_url,
        "etag": etag or "",
        'is_recurring': is_recurring,
        'raw_data': raw_data,
    }


def parse_ical_resource(
    raw_data: str,
    remote_url: str,
    etag: str | None,
) -> list[dict]:
    """
    Convertit UNE ressource iCalendar (un fichier .ics), pas un calendrier
    entier.

    Elle contient un événement simple, ou une série et ses occurrences
    modifiées. Tous ses VEVENT partagent donc le même UID.
    """
    ical = ICalendar.from_ical(raw_data)
    # Une ressource à plusieurs UID ferait apparaître des événements en double
    # ou en ferait disparaître : raw_data est déployé au complet, une fois.
    uids = set()
    events = []

    for component in ical.walk("VEVENT"):
        uid = component.get("UID")

        if uid is None or not str(uid).strip():
            raise ValueError("Un événement iCalendar n'a pas d'UID.")

        uids.add(str(uid))

        if len(uids) > 1:
            raise ValueError(
                "Une ressource iCalendar doit contenir un seul UID."
            )

        events.append(
            parse_ical_event(
                component=component,
                raw_data=raw_data,
                remote_url=remote_url,
                etag=etag,
            )
        )

    return events