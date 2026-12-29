from calendars.models import CalendarProvider
from .base import BaseCalendarProvider
from .icloud import ICloudCalendarProvider


PROVIDERS = {
    CalendarProvider.ICLOUD: ICloudCalendarProvider,
}


def get_provider(provider: str) -> BaseCalendarProvider:
    provider_class = PROVIDERS.get(provider)

    if provider_class is None:
        raise ValueError(f"Le fournisseur {provider} n'est pas pris en charge.")

    return provider_class()
