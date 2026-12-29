from abc import ABC, abstractmethod

from calendars.models import CalendarAccount, Calendar

class BaseCalendarProvider(ABC):

    @abstractmethod
    def get_calendars(self, account: CalendarAccount) -> list[dict]:
        pass

    @abstractmethod
    def get_events(self, calendar: Calendar) -> list[dict]:
        pass

