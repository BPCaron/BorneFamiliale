import json
from unittest.mock import patch

import httplib2
from django.test import TestCase
from google.auth.exceptions import RefreshError

from calendars.exceptions import GoogleAuthorizationRevokedError
from calendars.models import CalendarCredentialName, CalendarProvider
from calendars.services.accounts import connect_google_account
from calendars.services.google import get_calendars
from calendars.services.sync import sync_all, sync_calendars

from .helpers import create_calendar_account, create_calendars

# Seul le réseau est simulé : google-auth tente un vrai renouvellement du jeton.
HTTP_REQUEST = "httplib2.Http.request"


def http_response(status, data):
    return httplib2.Response({"status": str(status)}), json.dumps(data).encode("utf-8")


REVOKED = http_response(
    400,
    {"error": "invalid_grant", "error_description": "Token has been expired or revoked."},
)
TOKEN = http_response(200, {"access_token": "fake-access-token", "expires_in": 3599})
CALENDARS = http_response(200, {"items": [{"id": "family@example.com", "summary": "Famille"}]})


class GoogleRevokedAccessTests(TestCase):
    def setUp(self):
        self.account = create_calendar_account(
            email="google@example.com", provider=CalendarProvider.GOOGLE
        )
        self.account.remote_account_id = "123456789"
        self.account.save()
        self.account.set_credential(CalendarCredentialName.REFRESH_TOKEN, "old-refresh-token")

    def test_revoked_access_raises_explicit_error(self):
        with patch(HTTP_REQUEST, return_value=REVOKED):
            with self.assertRaises(GoogleAuthorizationRevokedError) as context:
                get_calendars(self.account)

        self.assertIn("reconnectez le compte", str(context.exception))
        self.assertNotIn("old-refresh-token", str(context.exception))

    def test_other_refresh_error_is_not_reported_as_revoked(self):
        response = http_response(401, {"error": "invalid_client"})

        with patch(HTTP_REQUEST, return_value=response):
            with self.assertRaises(RefreshError):
                get_calendars(self.account)

    def test_sync_keeps_local_data(self):
        create_calendars(self.account)

        with patch(HTTP_REQUEST, return_value=REVOKED):
            with self.assertLogs("calendars.services.sync", "ERROR") as logs:
                result = sync_all()

        self.account.refresh_from_db()
        self.assertEqual(result["failed"][0]["type"], "account")
        self.assertIn("reconnectez le compte", logs.output[0])
        self.assertEqual(self.account.calendars.count(), 3)
        self.assertTrue(self.account.is_active)
        self.assertIsNone(self.account.last_sync)

    def test_reconnecting_restores_access(self):
        with patch(HTTP_REQUEST, return_value=REVOKED):
            with self.assertRaises(GoogleAuthorizationRevokedError):
                sync_calendars(self.account)

        account = connect_google_account(
            user=self.account.user,
            account_data={"remote_account_id": "123456789", "email": "google@example.com"},
            refresh_token="new-refresh-token",
        )

        with patch(HTTP_REQUEST, side_effect=[TOKEN, CALENDARS]) as mock_request:
            sync_calendars(account)

        self.assertEqual(account.pk, self.account.pk)
        self.assertEqual(account.calendars.get().name, "Famille")
        self.assertIn("new-refresh-token", str(mock_request.call_args_list[0]))
