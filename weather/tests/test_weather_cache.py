from django.test import TestCase
from django.core.cache import cache
from unittest.mock import patch, call


from weather.models import WeatherLocation
from weather.services.weather import get_weather


class WeatherCacheTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.location = WeatherLocation.objects.create(
            name="Test Location",
            latitude=45.5,
            longitude=-73.5,
            is_default=True,
        )

    def setUp(self):
        cache.clear()

        self.weather_data = {
            "location": "Test Location",
            "temperature": -2.1,
            "feels_like": -5.5,
            "weather_code": 3,
            "is_day": False,
            "time": "2026-12-27T21:00",
            "timezone": "America/Toronto",
        }

    def tearDown(self):
        cache.clear()

    def test_cache_miss(self):
        with patch(
                "weather.services.weather.get_current_weather",
                return_value=self.weather_data,
        ) as mock_weather:
            result = get_weather(self.location)

        cache_key = f"weather:{self.location.pk}:{self.location.latitude:.6f}:{self.location.longitude:.6f}"
        cache_weather = cache.get(cache_key)

        self.assertEqual(result, self.weather_data)
        self.assertEqual(cache_weather, self.weather_data)
        self.assertEqual(mock_weather.call_count, 1)
        self.assertEqual(
            mock_weather.call_args.args,
            (self.location,),
        )

    def test_cache_hit(self):
        with patch(
                "weather.services.weather.get_current_weather",
                return_value=self.weather_data,
        ) as mock_weather:
            result_1 = get_weather(self.location)
            result_2 = get_weather(self.location)

        self.assertEqual(result_1, self.weather_data)
        self.assertEqual(result_2, self.weather_data)

        mock_weather.assert_called_once_with(self.location)

    def test_cache_refresh(self):
        updated_weather = {
            **self.weather_data,
            "temperature": -5.0,
        }

        cache_key = (
            f"weather:{self.location.pk}:"
            f"{self.location.latitude:.6f}:{self.location.longitude:.6f}"
        )

        with patch(
                "weather.services.weather.get_current_weather",
                side_effect=[self.weather_data, updated_weather],
        ) as mock_weather:
            result_1 = get_weather(self.location)

            cache.delete(cache_key)

            result_2 = get_weather(self.location)

        self.assertEqual(result_1, self.weather_data)
        self.assertEqual(result_2, updated_weather)
        self.assertEqual(mock_weather.call_count, 2)
        self.assertEqual(cache.get(cache_key), updated_weather)

    def test_cache_by_location(self):
        chalet_weather = {
            **self.weather_data,
            "location": "Chalet",
            "temperature": -12.0,
            "feels_like": -20.5,
        }

        chalet = WeatherLocation.objects.create(
            name="Chalet",
            latitude=45.8,
            longitude=-73.2,
            is_default=False,
        )

        cache_key = (
            f"weather:{self.location.pk}:"
            f"{self.location.latitude:.6f}:{self.location.longitude:.6f}"
        )

        chalet_cache_key = (
            f"weather:{chalet.pk}:"
            f"{chalet.latitude:.6f}:{chalet.longitude:.6f}"
        )


        with patch(
                "weather.services.weather.get_current_weather",
                side_effect=[self.weather_data, chalet_weather],
        ) as mock_weather:
            result_1 = get_weather(self.location)
            result_2 = get_weather(chalet)
            result_3 = get_weather(self.location)
            result_4 = get_weather(chalet)

        self.assertEqual(result_1, self.weather_data)
        self.assertEqual(result_2, chalet_weather)
        self.assertEqual(result_3, self.weather_data)
        self.assertEqual(result_4, chalet_weather)
        self.assertEqual(mock_weather.call_count, 2)
        self.assertEqual(cache.get(cache_key), self.weather_data)
        self.assertEqual(cache.get(chalet_cache_key), chalet_weather)
        self.assertEqual(
            mock_weather.call_args_list,
            [
                call(self.location),
                call(chalet),
            ],
        )

    def test_cache_after_location_change(self):
        updated_weather = {
            **self.weather_data,
            "temperature": -5.0,
        }
        cache_key = (
            f"weather:{self.location.pk}:"
            f"{self.location.latitude:.6f}:{self.location.longitude:.6f}"
        )

        with patch(
                "weather.services.weather.get_current_weather",
                side_effect=[self.weather_data, updated_weather],
        ) as mock_weather:
            result_1 = get_weather(self.location)
            self.location.latitude = 46.0
            self.location.longitude = -72.0
            self.location.save()
            self.location.refresh_from_db()
            result_2 = get_weather(self.location)

        updated_cache_key = (
            f"weather:{self.location.pk}:"
            f"{self.location.latitude:.6f}:{self.location.longitude:.6f}"
        )

        self.assertEqual(result_1, self.weather_data)
        self.assertEqual(result_2, updated_weather)
        self.assertEqual(mock_weather.call_count, 2)
        self.assertEqual(cache.get(cache_key), self.weather_data)
        self.assertEqual(cache.get(updated_cache_key), updated_weather)




