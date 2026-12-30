import caldav
from calendars.models import (
    Calendar,
    CalendarAccount,
    CalendarProvider,
    CalendarCredentialName,
)
from calendars.services.ical_parser import parse_ical_resource


ICLOUD_CALDAV_URL = "https://caldav.icloud.com/"


def get_client(account: CalendarAccount):
    if account.provider != CalendarProvider.ICLOUD:
        raise ValueError("Le fournisseur doit être iCloud.")

    password = account.get_credential(
        CalendarCredentialName.PASSWORD
    )

    return caldav.get_davclient(
        url=ICLOUD_CALDAV_URL,
        username=account.email,
        password=password,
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

        events = remote_calendar.search(
            event=True,
            expand=False,
        )

        formatted_events = []
        for event in events:
            formatted_events.extend(
                parse_ical_resource(raw_data=event.data, remote_url=str(event.url), etag=event.etag)
            )


        return formatted_events




