from calendars.models import Calendar, CalendarAccount

from ..google import get_calendars
from .base import BaseCalendarProvider


class GoogleCalendarProvider(BaseCalendarProvider):
    """Relie le contrat commun aux fonctions de services/google.py."""

    def get_calendars(self, account: CalendarAccount) -> list[dict]:
        return get_calendars(account)

    def get_events(self, calendar: Calendar) -> list[dict]:
        # Ne jamais renvoyer [] ici : la synchronisation y verrait un
        # calendrier vide et supprimerait les événements locaux.
        raise NotImplementedError("Les événements Google ne sont pas encore pris en charge.")
