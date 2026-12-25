import caldav
from django.conf import settings
from icalendar import Calendar as ICalendar
from datetime import datetime, date, UTC, timedelta
from django.utils import timezone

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
                is_all_day = isinstance(start, date) and not isinstance(start, datetime)
                recurrence_id = component.decoded("RECURRENCE-ID", None)
                if end is None:
                    if duration is not None:
                        end = start + duration
                    elif is_all_day:
                        end = start + timedelta(days=1)
                    else:
                        end = start


                if recurrence_id is None:
                    recurrence_id = ""
                elif isinstance(recurrence_id, datetime):
                    if timezone.is_aware(recurrence_id):
                        recurrence_id = recurrence_id.astimezone(UTC)

                    recurrence_id = recurrence_id.isoformat()
                else:
                    recurrence_id = recurrence_id.isoformat()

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
                }
                formatted_events.append(formatted_event)
        return formatted_events




