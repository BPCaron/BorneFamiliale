import caldav
from django.conf import settings
from icalendar import Calendar as ICalendar
from datetime import datetime
from django.utils import timezone

from .ical_utils import is_all_day_event, get_event_end, normalize_recurrence_id

url = "https://caldav.icloud.com/"  #
username = settings.APPLE_EMAIL
password = settings.APPLE_APP_PASSWORD


def get_client():
    return caldav.get_davclient(
        url=url,
        username=username,
        password=password,
        features="icloud",
    )


def get_calendars():
    with get_client() as client:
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


def get_events(calendar_id):
    with get_client() as client:
        principal = client.principal()
        calendar = principal.calendar(cal_id=calendar_id)

        tz = timezone.get_default_timezone()
        now = timezone.localtime()
        start = datetime(now.year, 1, 1, tzinfo=tz)

        events = calendar.search(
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




