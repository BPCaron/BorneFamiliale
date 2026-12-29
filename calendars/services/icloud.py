import caldav
from django.conf import settings
from icalendar import Calendar as ICalendar
from datetime import datetime
from django.utils import timezone
from calendars.models import CalendarAccount, CalendarProvider, Calendar

from .ical_utils import is_all_day_event, get_event_end, normalize_recurrence_id

ICLOUD_CALDAV_URL = "https://caldav.icloud.com/"


def get_client(account: CalendarAccount):
    if account.provider != CalendarProvider.ICLOUD:
        raise ValueError("Le fournisseur doit être iCloud.")

    if account.email != settings.APPLE_EMAIL:
        raise ValueError("Aucun identifiant configuré pour ce compte iCloud.")

    return caldav.get_davclient(
        url=ICLOUD_CALDAV_URL,
        username=account.email,
        password=settings.APPLE_APP_PASSWORD,
        features="icloud",
    )



def get_calendars(account: CalendarAccount):
    with get_client(account) as client:
        principal = client.principal()
        calendars = principal.calendars()
        all_calendars = []
        for cal in calendars:
            calendar = {
                'name': cal.name,
                'id': cal.id,
                'url': str(cal.url),
                'components': cal.get_supported_components(),
            }
            all_calendars.append(calendar)

        return all_calendars


def get_events(calendar: Calendar):
    with get_client(calendar.calendar_account) as client:
        principal = client.principal()
        remote_calendar = principal.calendar(
            cal_id=calendar.remote_id
        )

        tz = timezone.get_default_timezone()
        now = timezone.localtime()
        start = datetime(now.year, 1, 1, tzinfo=tz)

        events = remote_calendar.search(
            event=True,
            start=start,
            expand=False,
        )

        formatted_events = []
        for event in events:
            ical = ICalendar.from_ical(event.data)

            for component in ical.walk("VEVENT"):
                start = component.decoded("DTSTART")
                end = component.decoded("DTEND", None)
                duration = component.decoded("DURATION", None)
                is_all_day = is_all_day_event(start)
                recurrence_id = component.decoded("RECURRENCE-ID", None)
                end = get_event_end(start, end, duration, is_all_day)

                is_recurring = (
                        recurrence_id is None
                        and (
                                component.get("RRULE") is not None
                                or component.get("RDATE") is not None
                        )
                )
                recurrence_id = normalize_recurrence_id(recurrence_id)

                rrule = component.get("RRULE")

                formatted_event = {
                    'uid': str(component.get("UID")),
                    'title': str(component.get("SUMMARY", "")),
                    'location': str(component.get("LOCATION", "")),
                    'description': str(component.get("DESCRIPTION", "")),
                    'start': None if is_all_day else start,
                    'start_date': start if is_all_day else None,
                    'end': None if is_all_day else end,
                    'end_date': end if is_all_day else None,
                    'is_all_day': is_all_day,
                    'rrule': rrule.to_ical().decode("utf-8") if rrule else '',
                    'recurrence_id': recurrence_id,
                    'remote_url': str(event.url),
                    'raw_data': event.data,
                    'etag': event.etag or '',
                    'is_recurring': is_recurring,
                }
                formatted_events.append(formatted_event)
        return formatted_events




