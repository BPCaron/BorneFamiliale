from django.core.cache import cache
from weather.models import WeatherLocation
from .open_meteo import get_current_weather

CACHE_TIMEOUT = 15 * 60


def get_weather(location: WeatherLocation):
    cache_key = f"weather:{location.pk}:{location.latitude:.6f}:{location.longitude:.6f}"

    actual_weather = cache.get(cache_key)

    if actual_weather is None:
        actual_weather = get_current_weather(location)
        cache.set(cache_key, actual_weather, CACHE_TIMEOUT)

    return actual_weather