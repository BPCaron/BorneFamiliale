import logging

from django.core.cache import cache
from requests.exceptions import RequestException

from weather.models import WeatherLocation

from .open_meteo import get_current_weather

logger = logging.getLogger(__name__)
# Durées en secondes. Trois entrées de cache par lieu :
#   normale   météo récente, renvoyée sans appeler Open-Meteo
#   backup    dernière météo connue, utilisée pendant une panne
#   retry     présente après un échec, pour attendre avant de réessayer
#
# Sans réglage CACHES, Django garde ce cache en mémoire : il est vidé à
# chaque redémarrage.
CACHE_TIMEOUT = 15 * 60
BACKUP_CACHE_TIMEOUT = 24 * 60 * 60
RETRY_TIMEOUT = 60


def get_backup_weather(backup_cache_key: str):
    """Dernière météo connue, marquée comme périmée, ou None."""
    backup_weather = cache.get(backup_cache_key)

    if backup_weather is None:
        return None

    return {
        **backup_weather,
        "is_stale": True,
    }


def get_weather(location: WeatherLocation):
    """
    Météo d'un lieu, en limitant les appels à Open-Meteo.

    Renvoie None si Open-Meteo est injoignable et qu'il n'y a pas de secours.
    """
    # Les coordonnées font partie de la clé : déplacer le lieu invalide
    # automatiquement l'ancienne météo.
    cache_key = f"weather:{location.pk}:{location.latitude:.6f}:{location.longitude:.6f}"
    backup_cache_key = f"{cache_key}:backup"
    retry_cache_key = f"{cache_key}:retry"

    actual_weather = cache.get(cache_key)

    if actual_weather is not None:
        return actual_weather

    # Un échec récent : ne pas insister.
    if cache.get(retry_cache_key):
        return get_backup_weather(backup_cache_key)

    try:
        actual_weather = get_current_weather(location)

        cache.set(cache_key, actual_weather, CACHE_TIMEOUT)
        cache.set(backup_cache_key, actual_weather, BACKUP_CACHE_TIMEOUT)

        return actual_weather

    except RequestException as exc:
        cache.set(retry_cache_key, True, RETRY_TIMEOUT)

        logger.warning(
            "Impossible d'actualiser la météo pour %s : %s",
            location.name,
            exc,
        )

        return get_backup_weather(backup_cache_key)
