import json
import time
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import requests
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from google.auth.exceptions import GoogleAuthError, TransportError
from google.oauth2.credentials import Credentials
from oauthlib.oauth2 import InvalidClientError

from calendars.exceptions import (
    GoogleServiceUnavailableError,
    InvalidGoogleCodeError,
    InvalidGoogleTokenError,
    MissingGoogleScopesError,
)
from calendars.models import CalendarAccount, CalendarCredentialName, CalendarProvider
from calendars.oauth_views import REQUEST_MAX_AGE, REQUEST_SESSION_KEY
from calendars.services.google_oauth import (
    GOOGLE_SCOPES,
    GOOGLE_TOKEN_TIMEOUT,
    GOOGLE_TOKEN_URI,
    exchange_google_code,
    get_google_credentials,
    verify_google_id_token,
)

from .helpers import create_calendar_account

# Seul le réseau est simulé : les vraies bibliothèques OAuth sont exécutées.
HTTP_REQUEST = "requests.sessions.Session.request"
VERIFY_ID_TOKEN = "calendars.services.google_oauth.id_token.verify_oauth2_token"

google_settings = override_settings(
    GOOGLE_CLIENT_ID="test-client-id",
    GOOGLE_CLIENT_SECRET="test-client-secret",
    GOOGLE_REDIRECT_URI="http://localhost:8000/google/callback/",
)


def google_response(data, status=200):
    response = requests.Response()
    response.status_code = status
    body = data if isinstance(data, str) else json.dumps(data)
    response._content = body.encode("utf-8")
    # requests-oauthlib journalise la requête d'origine.
    response.request = requests.Request("POST", GOOGLE_TOKEN_URI).prepare()
    return response


def token_data(scopes=GOOGLE_SCOPES, **overrides):
    data = {
        "access_token": "fake-access-token",
        "refresh_token": "fake-refresh-token",
        "id_token": "fake-id-token",
        "expires_in": 3599,
        "token_type": "Bearer",
        "scope": " ".join(scopes),
    }
    data.update(overrides)
    return data


@google_settings
class ExchangeGoogleCodeTests(SimpleTestCase):
    def exchange(self, **mock_options):
        with patch(HTTP_REQUEST, **mock_options) as self.mock_request:
            return exchange_google_code(
                code="fake-code",
                state="fake-state",
                code_verifier="fake-verifier",
            )

    def test_success(self):
        credentials = self.exchange(return_value=google_response(token_data()))

        self.assertEqual(credentials.token, "fake-access-token")
        self.assertEqual(credentials.refresh_token, "fake-refresh-token")
        self.assertEqual(credentials.id_token, "fake-id-token")

        options = self.mock_request.call_args.kwargs
        self.assertEqual(options["timeout"], GOOGLE_TOKEN_TIMEOUT)
        self.assertEqual(options["data"]["code_verifier"], "fake-verifier")

    def test_response_without_scope(self):
        data = token_data()
        del data["scope"]

        credentials = self.exchange(return_value=google_response(data))

        self.assertEqual(credentials.refresh_token, "fake-refresh-token")

    def test_additional_scope_is_accepted(self):
        scopes = [*GOOGLE_SCOPES, "https://www.googleapis.com/auth/userinfo.profile"]

        credentials = self.exchange(return_value=google_response(token_data(scopes)))

        self.assertEqual(credentials.token, "fake-access-token")
        self.assertEqual(credentials.refresh_token, "fake-refresh-token")
        self.assertEqual(credentials.id_token, "fake-id-token")

    def test_missing_scope(self):
        with self.assertRaises(MissingGoogleScopesError) as context:
            self.exchange(return_value=google_response(token_data(GOOGLE_SCOPES[:-1])))

        self.assertEqual(context.exception.missing_scopes, {GOOGLE_SCOPES[-1]})

    def test_expired_code(self):
        with self.assertRaises(InvalidGoogleCodeError):
            self.exchange(return_value=google_response({"error": "invalid_grant"}, 400))

    def test_network_failure(self):
        for error in [requests.ConnectionError, requests.Timeout]:
            with self.subTest(error=error.__name__):
                with self.assertRaises(GoogleServiceUnavailableError):
                    self.exchange(side_effect=error("Erreur réseau simulée"))

    def test_google_server_failure(self):
        responses = {
            "html": "<html>502 Bad Gateway</html>",
            "server_error": {"error": "server_error"},
            "temporarily_unavailable": {"error": "temporarily_unavailable"},
        }
        for name, body in responses.items():
            with self.subTest(response=name):
                with self.assertRaises(GoogleServiceUnavailableError):
                    self.exchange(return_value=google_response(body, 502))

    def test_bad_configuration_is_not_hidden(self):
        # Un mauvais client_secret est notre erreur, pas une panne de Google.
        with self.assertRaises(InvalidClientError):
            self.exchange(return_value=google_response({"error": "invalid_client"}, 401))


@google_settings
class VerifyGoogleIdTokenTests(SimpleTestCase):
    def setUp(self):
        self.credentials = Credentials(token="fake", id_token="fake-id-token")
        self.payload = {
            "sub": "123456789",
            "email": "google@example.com",
            "email_verified": True,
            "nonce": "fake-nonce",
        }

    def verify(self, nonce="fake-nonce"):
        with patch(VERIFY_ID_TOKEN, return_value=self.payload) as self.mock_verify:
            return verify_google_id_token(self.credentials, nonce)

    def test_success(self):
        self.assertEqual(
            self.verify(),
            {"remote_account_id": "123456789", "email": "google@example.com"},
        )
        self.assertEqual(self.mock_verify.call_args.kwargs["audience"], "test-client-id")

    def test_missing_id_token(self):
        with self.assertRaises(InvalidGoogleTokenError):
            verify_google_id_token(Credentials(token="fake"), "fake-nonce")

    def test_invalid_nonce(self):
        for nonce in ["another-nonce", ""]:
            with self.subTest(nonce=nonce):
                with self.assertRaises(InvalidGoogleTokenError):
                    self.verify(nonce=nonce)

    def test_incomplete_or_unverified_payload(self):
        for field, value in [("sub", ""), ("email", ""), ("email_verified", False)]:
            with self.subTest(field=field):
                original = self.payload[field]
                self.payload[field] = value

                with self.assertRaises(InvalidGoogleTokenError):
                    self.verify()

                self.payload[field] = original

    def test_library_errors(self):
        cases = [
            (TransportError("x"), GoogleServiceUnavailableError),
            (ValueError("x"), InvalidGoogleTokenError),
            (GoogleAuthError("x"), InvalidGoogleTokenError),
        ]
        for error, expected in cases:
            with self.subTest(error=type(error).__name__):
                with patch(VERIFY_ID_TOKEN, side_effect=error):
                    with self.assertRaises(expected):
                        verify_google_id_token(self.credentials, "fake-nonce")


@google_settings
class GetGoogleCredentialsTests(TestCase):
    def test_google_account(self):
        account = create_calendar_account(
            email="google@example.com", provider=CalendarProvider.GOOGLE
        )
        account.set_credential(CalendarCredentialName.REFRESH_TOKEN, "fake-refresh-token")

        credentials = get_google_credentials(account)

        self.assertEqual(credentials.refresh_token, "fake-refresh-token")
        self.assertEqual(credentials.client_id, "test-client-id")

    def test_other_provider(self):
        account = create_calendar_account(
            email="icloud@example.com", provider=CalendarProvider.ICLOUD
        )

        with self.assertRaises(ValueError):
            get_google_credentials(account)


@google_settings
class GoogleOAuthViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            email="bruno@example.com", password="TestPassword123!"
        )

    def setUp(self):
        self.client.force_login(self.user)
        self.connect_url = reverse("google_oauth:connect")
        self.callback_url = reverse("google_oauth:callback")

    def start(self):
        """Lance la connexion et renvoie les paramètres envoyés à Google."""
        response = self.client.get(self.connect_url)
        self.assertEqual(response.status_code, 302)
        return {name: values[0] for name, values in parse_qs(urlparse(response.url).query).items()}

    def callback(self, token=None, error=None, payload=None):
        """Parcours complet, avec les réponses de Google simulées."""
        params = self.start()
        data = {
            "sub": "123456789",
            "email": "google@example.com",
            "email_verified": True,
            "nonce": params["nonce"],
            **(payload or {}),
        }
        options = (
            {"side_effect": error}
            if error
            else {"return_value": google_response(token or token_data())}
        )
        with patch(HTTP_REQUEST, **options), patch(VERIFY_ID_TOKEN, return_value=data):
            return self.finish({"state": params["state"], "code": "fake-code"})

    def finish(self, query):
        """Retour de Google, suivi de la redirection vers la page de résultat."""
        response = self.client.get(self.callback_url, query, follow=True)
        # L'adresse finale ne contient aucun paramètre, donc pas de code.
        self.assertEqual(response.redirect_chain, [(reverse("google_oauth:result"), 302)])
        return response

    def test_anonymous_user_reaches_login_page(self):
        self.client.logout()

        for url in [self.connect_url, self.callback_url]:
            with self.subTest(url=url):
                response = self.client.get(url, follow=True)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    response.redirect_chain[0][0].split("?")[0], reverse("admin:login")
                )

    def test_connect_redirects_to_google(self):
        params = self.start()
        oauth_request = self.client.session[REQUEST_SESSION_KEY]

        self.assertEqual(params["access_type"], "offline")
        self.assertEqual(params["prompt"], "consent")
        self.assertEqual(params["code_challenge_method"], "S256")
        self.assertEqual(set(params["scope"].split()), set(GOOGLE_SCOPES))
        self.assertEqual(params["state"], oauth_request["state"])
        self.assertEqual(params["nonce"], oauth_request["nonce"])

    def test_callback_success(self):
        response = self.callback()

        self.assertEqual(response.status_code, 200)
        account = CalendarAccount.objects.get()
        self.assertEqual(account.user, self.user)
        self.assertEqual(account.remote_account_id, "123456789")
        self.assertEqual(
            account.get_credential(CalendarCredentialName.REFRESH_TOKEN), "fake-refresh-token"
        )
        self.assertNotContains(response, "fake-refresh-token")

    def test_result_can_be_reloaded(self):
        self.callback()

        response = self.client.get(reverse("google_oauth:result"))

        self.assertContains(response, "google@example.com")

    def test_result_without_recent_connection(self):
        response = self.client.get(reverse("google_oauth:result"))

        self.assertEqual(response.status_code, 404)

    def test_refused_consent_clears_request(self):
        params = self.start()
        query = {"state": params["state"], "error": "access_denied"}

        self.assertContains(self.finish(query), "refusée", status_code=400)
        # State, code_verifier et nonce sont tous retirés.
        self.assertNotIn(REQUEST_SESSION_KEY, self.client.session)
        self.assertNotIn(params["nonce"], str(dict(self.client.session)))

        # La même demande ne peut pas servir deux fois.
        self.assertContains(self.finish(query), "État OAuth invalide", status_code=400)

    def test_expired_request(self):
        params = self.start()

        with patch("calendars.oauth_views.time.time") as mock_time:
            mock_time.return_value = time.time_ns() / 1e9 + REQUEST_MAX_AGE + 5
            with patch(HTTP_REQUEST) as mock_request:
                response = self.finish({"state": params["state"], "code": "fake-code"})

        self.assertContains(response, "a expiré", status_code=400)
        self.assertNotIn(REQUEST_SESSION_KEY, self.client.session)
        mock_request.assert_not_called()

    def test_invalid_state_keeps_pending_request(self):
        self.start()

        for query in [{"code": "x"}, {"code": "x", "state": "another-state"}]:
            with self.subTest(query=query):
                self.assertEqual(self.finish(query).status_code, 400)
                self.assertIn(REQUEST_SESSION_KEY, self.client.session)

    def test_callback_without_code(self):
        params = self.start()

        response = self.finish({"state": params["state"]})

        self.assertContains(response, "autorisation manquant", status_code=400)

    def test_callback_google_errors(self):
        cases = {
            "réseau": ({"error": requests.ConnectionError("x")}, 503),
            "code expiré": ({"token": {"error": "invalid_grant"}}, 400),
            "autorisation manquante": ({"token": token_data(GOOGLE_SCOPES[:-1])}, 403),
            "nonce invalide": ({"payload": {"nonce": "another-nonce"}}, 403),
            "sans refresh token": ({"token": token_data(refresh_token=None)}, 400),
        }
        for name, (options, status) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(self.callback(**options).status_code, status)
                self.assertEqual(CalendarAccount.objects.count(), 0)

    def test_callback_account_linked_to_another_user(self):
        self.callback()
        other_user = get_user_model().objects.create_user(
            email="marie@example.com", password="TestPassword123!"
        )
        self.client.force_login(other_user)

        self.assertEqual(self.callback().status_code, 409)
        self.assertEqual(CalendarAccount.objects.get().user, self.user)

    def test_callback_email_conflict(self):
        self.callback()

        self.assertEqual(self.callback(payload={"sub": "987654321"}).status_code, 409)
        self.assertEqual(CalendarAccount.objects.count(), 1)
