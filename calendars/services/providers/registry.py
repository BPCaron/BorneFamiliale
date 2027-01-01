from calendars.models import CalendarProvider

from .base import BaseCalendarProvider
from .google import GoogleCalendarProvider
from .icloud import ICloudCalendarProvider

# Fournisseurs pris en charge. Google importe ses calendriers, mais pas encore
# leurs événements : chacun est compté en échec par la synchronisation.
PROVIDERS = {
    CalendarProvider.ICLOUD: ICloudCalendarProvider,
    CalendarProvider.GOOGLE: GoogleCalendarProvider,
}


def get_provider(provider: str) -> BaseCalendarProvider:
    """Renvoie le fournisseur correspondant au champ provider d'un compte."""
    provider_class = PROVIDERS.get(provider)

    if provider_class is None:
        raise ValueError(f"Le fournisseur {provider} n'est pas pris en charge.")

    return provider_class()
