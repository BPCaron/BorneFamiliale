from rest_framework import serializers


class WeatherSerializer(serializers.Serializer):
    location = serializers.CharField()
    temperature = serializers.FloatField()
    feels_like = serializers.FloatField()
    weather_code = serializers.IntegerField()
    is_day = serializers.BooleanField()
    time = serializers.CharField()
    timezone = serializers.CharField()
    is_stale = serializers.BooleanField(default=False)