from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from weather.models import WeatherLocation


class WeatherAPITest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.location = WeatherLocation.objects.create(
            name="Test Location",
            latitude="45.500000",
            longitude="-73.500000",
            is_default=True,
        )

    def setUp(self):
        self.url = reverse("weather-current")

        self.weather_data = {
            "location": "Test Location",
            "temperature": -2.1,
            "feels_like": -5.5,
            "weather_code": 3,
            "is_day": False,
            "time": "2026-12-28T08:00",
            "timezone": "America/Toronto",
        }

    def test_current_weather(self):
        expected_weather = {
            **self.weather_data,
            "is_stale": False,
        }

        with patch(
            "weather.views.get_weather",
            return_value=self.weather_data,
        ) as mock_weather:
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, expected_weather)

        mock_weather.assert_called_once_with(self.location)

    def test_stale_weather(self):
        stale_weather = {
            **self.weather_data,
            "is_stale": True,
        }

        with patch(
            "weather.views.get_weather",
            return_value=stale_weather,
        ) as mock_weather:
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, stale_weather)
        self.assertTrue(response.data["is_stale"])

        mock_weather.assert_called_once_with(self.location)

    def test_no_default_location(self):
        self.location.is_default = False
        self.location.save(update_fields=["is_default"])

        with patch(
            "weather.views.get_weather",
        ) as mock_weather:
            response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.assertEqual(
            response.data,
            {"detail": "Aucune localisation météo configurée."},
        )

        mock_weather.assert_not_called()

    def test_weather_unavailable(self):
        with patch(
            "weather.views.get_weather",
            return_value=None,
        ) as mock_weather:
            response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )

        self.assertEqual(
            response.data,
            {"detail": "Les données météo sont indisponibles."},
        )

        mock_weather.assert_called_once_with(self.location)

    def test_uses_default_location(self):
        other_location = WeatherLocation.objects.create(
            name="Chalet",
            latitude="46.000000",
            longitude="-72.000000",
            is_default=False,
        )

        self.location.is_default = False
        self.location.save(update_fields=["is_default"])

        other_location.is_default = True
        other_location.save(update_fields=["is_default"])

        other_weather = {
            **self.weather_data,
            "location": "Chalet",
            "temperature": -12.0,
            "feels_like": -18.0,
        }

        expected_weather = {
            **other_weather,
            "is_stale": False,
        }

        with patch(
            "weather.views.get_weather",
            return_value=other_weather,
        ) as mock_weather:
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, expected_weather)

        mock_weather.assert_called_once_with(other_location)
