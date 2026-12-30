from calendars.models import CalendarProvider
from .base import BaseCalendarProvider
from .icloud import ICloudCalendarProvider


# Fournisseurs réellement pris en charge. Google figure dans les choix du
# modèle, mais pas ici : synchroniser un tel compte lève une erreur.
PROVIDERS = {
    CalendarProvider.ICLOUD: ICloudCalendarProvider,
}


def get_provider(provider: str) -> BaseCalendarProvider:
    """Renvoie le fournisseur correspondant au champ provider d'un compte."""
    provider_class = PROVIDERS.get(provider)

    if provider_class is None:
        raise ValueError(f"Le fournisseur {provider} n'est pas pris en charge.")

    return provider_class()
