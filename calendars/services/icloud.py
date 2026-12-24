import caldav
from django.conf import settings

url = "https://caldav.icloud.com/"  #
username = settings.APPLE_EMAIL
password = settings.APPLE_APP_PASSWORD

def get_calendars():
    with caldav.get_davclient(url=url, username=username, password=password, features="icloud") as client:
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