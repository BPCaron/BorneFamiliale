from abc import ABC, abstractmethod

from calendars.models import Calendar, CalendarAccount


class BaseCalendarProvider(ABC):
    """
    Contrat que chaque fournisseur doit respecter.

    Pour en ajouter un : créer une sous-classe, puis l'inscrire dans
    registry.py. En cas de panne, les méthodes doivent lever une exception et
    ne jamais renvoyer une liste partielle, car la synchronisation supprime ce
    qui est absent.
    """

    @abstractmethod
    def get_calendars(self, account: CalendarAccount) -> list[dict]:
        """Renvoie des dictionnaires avec id, name, url et components."""
        pass

    @abstractmethod
    def get_events(self, calendar: Calendar) -> list[dict]:
        """Renvoie des dictionnaires comme ceux de parse_ical_resource()."""
        pass
