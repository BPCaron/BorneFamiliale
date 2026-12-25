from datetime import datetime, date, timedelta, UTC
from django.utils import timezone


def is_all_day_event(start: date | datetime) -> bool:
    return isinstance(start, date) and not isinstance(start, datetime)

def get_event_end(
    start: date | datetime,
    end: date | datetime | None,
    duration: timedelta | None,
    is_all_day: bool,
) -> date | datetime:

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
    if recurrence_id is None:
        recurrence_id = ""
    elif isinstance(recurrence_id, datetime):
        if timezone.is_aware(recurrence_id):
            recurrence_id = recurrence_id.astimezone(UTC)

        recurrence_id = recurrence_id.isoformat()
    else:
        recurrence_id = recurrence_id.isoformat()

    return recurrence_id