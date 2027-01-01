from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from calendars.services.google import (
    _normalize_calendar,
    _paginate,
    get_calendars,
)


class GooglePaginationTests(SimpleTestCase):
    def test_paginate_single_page(self):
        resource = Mock()
        request = Mock()

        request.execute.return_value = {
            "items": [
                {"id": "1"},
                {"id": "2"},
            ]
        }

        resource.list_next.return_value = None

        results = list(_paginate(resource, request))

        self.assertEqual(
            results,
            [
                {"id": "1"},
                {"id": "2"},
            ],
        )

        request.execute.assert_called_once()
        resource.list_next.assert_called_once()

    def test_paginate_is_lazy(self):
        resource = Mock()
        request = Mock()

        request.execute.return_value = {"items": [{"id": "1"}]}

        generator = _paginate(resource, request)

        request.execute.assert_not_called()

        next(generator)

        request.execute.assert_called_once()

    def test_paginate_multiple_pages(self):
        resource = Mock()

        first_request = Mock()
        second_request = Mock()

        first_request.execute.return_value = {
            "items": [
                {"id": "1"},
                {"id": "2"},
            ],
            "nextPageToken": "page_2",
        }

        second_request.execute.return_value = {
            "items": [
                {"id": "3"},
                {"id": "4"},
            ],
        }

        resource.list_next.side_effect = [
            second_request,
            None,
        ]

        results = list(_paginate(resource, first_request))

        self.assertEqual(
            results,
            [
                {"id": "1"},
                {"id": "2"},
                {"id": "3"},
                {"id": "4"},
            ],
        )

        first_request.execute.assert_called_once()
        second_request.execute.assert_called_once()
        self.assertEqual(resource.list_next.call_count, 2)

    def test_paginate_empty_page_with_next_page(self):
        resource = Mock()

        first_request = Mock()
        second_request = Mock()

        first_request.execute.return_value = {
            "items": [],
            "nextPageToken": "page_2",
        }

        second_request.execute.return_value = {
            "items": [{"id": "1"}],
        }

        resource.list_next.side_effect = [
            second_request,
            None,
        ]

        results = list(_paginate(resource, first_request))

        self.assertEqual(results, [{"id": "1"}])
        second_request.execute.assert_called_once()

    def test_paginate_network_failure_on_second_page(self):
        resource = Mock()

        first_request = Mock()
        second_request = Mock()

        first_request.execute.return_value = {
            "items": [{"id": "1"}],
            "nextPageToken": "page_2",
        }

        second_request.execute.side_effect = ConnectionError("Erreur réseau simulée.")

        resource.list_next.return_value = second_request

        with self.assertRaises(ConnectionError):
            list(_paginate(resource, first_request))

        first_request.execute.assert_called_once()
        second_request.execute.assert_called_once()
        resource.list_next.assert_called_once()


class GoogleCalendarNormalizationTests(SimpleTestCase):
    def setUp(self):
        self.calendar = {
            "id": "family@example.com",
            "summary": "Famille",
            "timeZone": "America/Toronto",
            "accessRole": "owner",
        }

    def test_normalize_calendar(self):
        result = _normalize_calendar(self.calendar)

        self.assertEqual(
            result,
            {
                "id": "family@example.com",
                "name": "Famille",
                "url": ("https://www.googleapis.com/calendar/v3/calendars/family%40example.com"),
                "components": ["VEVENT"],
            },
        )

    def test_normalize_calendar_with_summary_override(self):
        self.calendar["summaryOverride"] = "Calendrier familial"

        result = _normalize_calendar(self.calendar)

        self.assertEqual(result["name"], "Calendrier familial")

    def test_normalize_calendar_with_empty_summary_override(self):
        self.calendar["summaryOverride"] = ""

        result = _normalize_calendar(self.calendar)

        self.assertEqual(result["name"], "Famille")

    def test_normalize_calendar_with_special_characters(self):
        self.calendar["id"] = "fr.canadian#holiday@group.v.calendar.google.com"

        result = _normalize_calendar(self.calendar)

        self.assertEqual(
            result["url"],
            "https://www.googleapis.com/calendar/v3/calendars/"
            "fr.canadian%23holiday%40group.v.calendar.google.com",
        )


class GoogleCalendarServiceTests(SimpleTestCase):
    def setUp(self):
        self.account = Mock()

    @patch("calendars.services.google.get_client")
    def test_get_calendars(self, mock_get_client):
        client = mock_get_client.return_value
        resource = client.calendarList.return_value
        request = resource.list.return_value

        request.execute.return_value = {
            "items": [
                {
                    "id": "calendar1",
                    "summary": "Famille",
                },
                {
                    "id": "calendar2",
                    "summary": "Travail",
                },
            ]
        }

        resource.list_next.return_value = None

        results = get_calendars(self.account)

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["name"], "Famille")
        self.assertEqual(results[1]["name"], "Travail")

        mock_get_client.assert_called_once_with(self.account)
        resource.list.assert_called_once_with(maxResults=100, showHidden=True)
        request.execute.assert_called_once()

    @patch("calendars.services.google.get_client")
    def test_get_calendars_propagates_network_error(self, mock_get_client):
        client = mock_get_client.return_value
        resource = client.calendarList.return_value
        first_request = resource.list.return_value
        second_request = Mock()

        first_request.execute.return_value = {
            "items": [
                {
                    "id": "calendar1",
                    "summary": "Famille",
                }
            ],
            "nextPageToken": "page_2",
        }

        resource.list_next.return_value = second_request

        second_request.execute.side_effect = ConnectionError("Erreur réseau simulée.")

        with self.assertRaises(ConnectionError):
            get_calendars(self.account, page_size=1)

        resource.list.assert_called_once_with(maxResults=1, showHidden=True)
        second_request.execute.assert_called_once()
