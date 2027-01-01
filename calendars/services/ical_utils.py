from datetime import UTC, date, datetime, timedelta

from django.utils import timezone


def is_all_day_event(start: date | datetime) -> bool:
    """
    Vrai si le début est une date sans heure.

    datetime hérite de date : tester date seul serait toujours vrai.
    """
    return isinstance(start, date) and not isinstance(start, datetime)


def get_event_end(
    start: date | datetime,
    end: date | datetime | None,
    duration: timedelta | None,
    is_all_day: bool,
) -> date | datetime:
    """
    Détermine la fin d'un événement, toujours exclue.

    La norme iCalendar permet DTEND, DURATION, ou aucun des deux. Sans
    indication, une journée entière dure un jour et un événement avec heures
    n'a pas de durée.
    """

    if end is None:
        if duration is not None:
            end = start + duration
        elif is_all_day:
            end = start + timedelta(days=1)
        else:
            end = start

    return end


def normalize_recurrence_id(
    recurrence_id: date | datetime | None,
) -> str:
    """
    Convertit la date d'origine d'une occurrence en texte ISO, en UTC.

    Le même instant donne ainsi toujours le même texte, quel que soit le
    fuseau utilisé par le fournisseur. Ce texte sert de clé pour retrouver
    l'occurrence dans la base.
    """
    if recurrence_id is None:
        recurrence_id = ""
    elif isinstance(recurrence_id, datetime):
        if timezone.is_aware(recurrence_id):
            recurrence_id = recurrence_id.astimezone(UTC)

        recurrence_id = recurrence_id.isoformat()
    else:
        recurrence_id = recurrence_id.isoformat()

    return recurrence_id
