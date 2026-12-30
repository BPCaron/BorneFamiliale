from .base import BaseCalendarProvider
from ..icloud import get_calendars, get_events
from calendars.models import CalendarAccount, Calendar

class ICloudCalendarProvider(BaseCalendarProvider):
    """Relie le contrat commun aux fonctions de services/icloud.py."""

    def get_calendars(self, account: CalendarAccount) -> list[dict]:
        return get_calendars(account)

    def get_events(self, calendar: Calendar) -> list[dict]:
        return get_events(calendar)



