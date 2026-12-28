from django.test import TestCase
from django.core.cache import cache
from unittest.mock import patch, call
from requests.exceptions import RequestException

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


    def test_backup_cache_is_populated(self):
        with patch(
                "weather.services.weather.get_current_weather",
                return_value=self.weather_data,
        ) as mock_weather:
            result = get_weather(self.location)

        cache_key = f"weather:{self.location.pk}:{self.location.latitude:.6f}:{self.location.longitude:.6f}"
        backup_cache_key = f"{cache_key}:backup"
        cache_weather = cache.get(cache_key)
        backup_cache_weather = cache.get(backup_cache_key)

        self.assertEqual(result, self.weather_data)
        self.assertEqual(cache_weather, self.weather_data)
        self.assertEqual(backup_cache_weather, self.weather_data)
        mock_weather.assert_called_once_with(self.location)


    def test_weather_provider_failure_with_backup(self):
        cache_key = f"weather:{self.location.pk}:{self.location.latitude:.6f}:{self.location.longitude:.6f}"
        backup_cache_key = f"{cache_key}:backup"
        expected_weather = {
            **self.weather_data,
            "is_stale": True,
        }
        with patch(
                "weather.services.weather.get_current_weather",
                side_effect=[
                    self.weather_data,
                    RequestException("Connexion impossible"),
                ],
        ) as mock_weather:
            result_1 = get_weather(self.location)

            cache.delete(cache_key)

            result_2 = get_weather(self.location)
        backup_cache = cache.get(backup_cache_key)
        self.assertEqual(result_1, self.weather_data)
        self.assertEqual(result_2, expected_weather)
        self.assertEqual(backup_cache, self.weather_data)
        self.assertIsNone(cache.get(cache_key))
        self.assertEqual(mock_weather.call_count, 2)

    def test_weather_provider_failure_without_backup(self):
        cache_key = (
            f"weather:{self.location.pk}:"
            f"{self.location.latitude:.6f}:"
            f"{self.location.longitude:.6f}"
        )
        backup_cache_key = f"{cache_key}:backup"
        retry_cache_key = f"{cache_key}:retry"

        with patch(
                "weather.services.weather.get_current_weather",
                side_effect=RequestException("Connexion impossible"),
        ) as mock_weather:
            result = get_weather(self.location)

        self.assertIsNone(result)
        self.assertIsNone(cache.get(cache_key))
        self.assertIsNone(cache.get(backup_cache_key))
        self.assertIs(cache.get(retry_cache_key), True)

        mock_weather.assert_called_once_with(self.location)

    def test_weather_provider_failure_logging(self):
        with patch(
                "weather.services.weather.get_current_weather",
                side_effect=RequestException("Connexion impossible"),
        ):
            with self.assertLogs(
                    "weather.services.weather",
                    level="WARNING",
            ) as logs:
                get_weather(self.location)

        self.assertEqual(len(logs.records), 1)
        self.assertEqual(logs.records[0].levelname, "WARNING")
        self.assertEqual(logs.records[0].name, "weather.services.weather")
        log_message = logs.records[0].getMessage()
        self.assertIn("Connexion impossible", log_message)
        self.assertIn(str(self.location), log_message)

    def test_retry_cache_is_populated(self):
        cache_key = (
            f"weather:{self.location.pk}:"
            f"{self.location.latitude:.6f}:"
            f"{self.location.longitude:.6f}"
        )
        retry_cache_key = f"{cache_key}:retry"

        with patch(
                "weather.services.weather.get_current_weather",
                side_effect=RequestException("Connexion impossible"),
        ) as mock_weather:
            result = get_weather(self.location)

        self.assertIsNone(result)
        self.assertIsNone(cache.get(cache_key))
        self.assertIs(cache.get(retry_cache_key), True)

        mock_weather.assert_called_once_with(self.location)

    def test_retry_prevents_api_call_with_backup(self):
        cache_key = (
            f"weather:{self.location.pk}:"
            f"{self.location.latitude:.6f}:"
            f"{self.location.longitude:.6f}"
        )
        backup_cache_key = f"{cache_key}:backup"
        retry_cache_key = f"{cache_key}:retry"

        expected_weather = {
            **self.weather_data,
            "is_stale": True,
        }

        with patch(
                "weather.services.weather.get_current_weather",
                side_effect=[
                    self.weather_data,
                    RequestException("Connexion impossible"),
                ],
        ) as mock_weather:
            result_1 = get_weather(self.location)

            cache.delete(cache_key)

            result_2 = get_weather(self.location)
            result_3 = get_weather(self.location)
            result_4 = get_weather(self.location)

        self.assertEqual(result_1, self.weather_data)
        self.assertEqual(result_2, expected_weather)
        self.assertEqual(result_3, expected_weather)
        self.assertEqual(result_4, expected_weather)

        self.assertEqual(mock_weather.call_count, 2)

        self.assertIsNone(cache.get(cache_key))
        self.assertEqual(cache.get(backup_cache_key), self.weather_data)
        self.assertIs(cache.get(retry_cache_key), True)

    def test_retry_prevents_api_call_without_backup(self):
        cache_key = (
            f"weather:{self.location.pk}:"
            f"{self.location.latitude:.6f}:"
            f"{self.location.longitude:.6f}"
        )
        backup_cache_key = f"{cache_key}:backup"
        retry_cache_key = f"{cache_key}:retry"

        with patch(
                "weather.services.weather.get_current_weather",
                side_effect=RequestException("Connexion impossible"),
        ) as mock_weather:
            result_1 = get_weather(self.location)
            result_2 = get_weather(self.location)
            result_3 = get_weather(self.location)

        self.assertIsNone(result_1)
        self.assertIsNone(result_2)
        self.assertIsNone(result_3)

        self.assertIsNone(cache.get(cache_key))
        self.assertIsNone(cache.get(backup_cache_key))
        self.assertIs(cache.get(retry_cache_key), True)

        mock_weather.assert_called_once_with(self.location)

    def test_weather_recovery_after_retry(self):
        cache_key = (
            f"weather:{self.location.pk}:"
            f"{self.location.latitude:.6f}:"
            f"{self.location.longitude:.6f}"
        )
        backup_cache_key = f"{cache_key}:backup"
        retry_cache_key = f"{cache_key}:retry"

        updated_weather = {
            **self.weather_data,
            "temperature": -5.0,
        }

        expected_stale_weather = {
            **self.weather_data,
            "is_stale": True,
        }

        with patch(
                "weather.services.weather.get_current_weather",
                side_effect=[
                    self.weather_data,
                    RequestException("Connexion impossible"),
                    updated_weather,
                ],
        ) as mock_weather:
            result_1 = get_weather(self.location)

            cache.delete(cache_key)

            result_2 = get_weather(self.location)
            result_3 = get_weather(self.location)

            self.assertIs(cache.get(retry_cache_key), True)

            # Simuler l'expiration du délai de retry
            cache.delete(retry_cache_key)

            result_4 = get_weather(self.location)
            result_5 = get_weather(self.location)

        self.assertEqual(result_1, self.weather_data)
        self.assertEqual(result_2, expected_stale_weather)
        self.assertEqual(result_3, expected_stale_weather)
        self.assertEqual(result_4, updated_weather)
        self.assertEqual(result_5, updated_weather)

        self.assertEqual(mock_weather.call_count, 3)

        self.assertEqual(cache.get(cache_key), updated_weather)
        self.assertEqual(cache.get(backup_cache_key), updated_weather)
        self.assertIsNone(cache.get(retry_cache_key))