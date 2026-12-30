import requests
from weather.models import WeatherLocation

BASE_URL = "https://api.open-meteo.com/v1/forecast"


def get_current_weather(location: WeatherLocation):
    """
    Interroge Open-Meteo et renomme les champs pour notre API.

    Lève une RequestException en cas de panne ou de délai dépassé.
    """
    latitude = location.latitude
    longitude = location.longitude
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current":"temperature_2m,apparent_temperature,weather_code,is_day",
        "timezone": "auto",
        "temperature_unit": "celsius"
    }
    response = requests.get(
        BASE_URL,
        params=params,
        timeout=10
    )
    # Transforme une réponse 4xx ou 5xx en exception.
    response.raise_for_status()

    data = response.json()
    current = data["current"]

    actual_weather = {
        "location": location.name,
        "temperature": current["temperature_2m"],
        "feels_like": current["apparent_temperature"],
        "weather_code": current["weather_code"],
        "is_day": bool(current["is_day"]),
        "time": current["time"],
        "timezone": data["timezone"]
    }

    return actual_weather