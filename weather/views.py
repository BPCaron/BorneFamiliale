from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import WeatherLocation
from .serializers import WeatherSerializer
from .services.weather import get_weather


# Météo actuelle du lieu par défaut. En # et non en docstring, car l'API
# navigable de DRF affiche publiquement les docstrings.
class CurrentWeatherView(APIView):
    def get(self, request):
        location = WeatherLocation.objects.filter(is_default=True).first()

        if location is None:
            return Response(
                {"detail": "Aucune localisation météo configurée."},
                status=status.HTTP_404_NOT_FOUND,
            )
        weather = get_weather(location)

        if weather is None:
            return Response(
                {"detail": "Les données météo sont indisponibles."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        serializer = WeatherSerializer(weather)

        return Response(serializer.data)
