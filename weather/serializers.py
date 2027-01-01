from rest_framework import serializers


class WeatherSerializer(serializers.Serializer):
    """Format de la réponse, décrit côté React dans web/app/types/weather.ts."""

    location = serializers.CharField()
    temperature = serializers.FloatField()
    feels_like = serializers.FloatField()
    weather_code = serializers.IntegerField()
    is_day = serializers.BooleanField()
    time = serializers.CharField()
    timezone = serializers.CharField()
    # Vrai si Open-Meteo est injoignable et qu'on sert les données de secours.
    is_stale = serializers.BooleanField(default=False)
