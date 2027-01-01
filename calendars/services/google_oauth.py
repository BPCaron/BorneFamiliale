import secrets

import requests
from django.conf import settings
from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport.requests import Request
from google.oauth2 import id_token
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from oauthlib.oauth2 import (
    InvalidGrantError,
    MissingTokenError,
    ServerError,
    TemporarilyUnavailableError,
)

from calendars.exceptions import (
    GoogleServiceUnavailableError,
    InvalidGoogleCodeError,
    InvalidGoogleTokenError,
    MissingGoogleScopesError,
)
from calendars.models import (
    CalendarAccount,
    CalendarCredentialName,
    CalendarProvider,
)

from .types import RemoteAccountData

GOOGLE_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/calendar.calendarlist.readonly",
    "https://www.googleapis.com/auth/calendar.events.readonly",
]

GOOGLE_AUTH_URI = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URI = "https://oauth2.googleapis.com/token"

# Délai maximal, en secondes, pour échanger le code contre un jeton.
GOOGLE_TOKEN_TIMEOUT = 10


def get_google_flow(
    state: str | None = None,
    code_verifier: str | None = None,
) -> Flow:

    client_config = {
        "web": {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "auth_uri": GOOGLE_AUTH_URI,
            "token_uri": GOOGLE_TOKEN_URI,
        }
    }

    return Flow.from_client_config(
        client_config=client_config,
        scopes=GOOGLE_SCOPES,
        redirect_uri=settings.GOOGLE_REDIRECT_URI,
        state=state,
        code_verifier=code_verifier,
        autogenerate_code_verifier=code_verifier is None,
    )


def exchange_google_code(
    code: str,
    state: str,
    code_verifier: str,
) -> Credentials:

    flow = get_google_flow(
        state=state,
        code_verifier=code_verifier,
    )

    try:
        flow.fetch_token(code=code, timeout=GOOGLE_TOKEN_TIMEOUT)

    except InvalidGrantError as exc:
        raise InvalidGoogleCodeError("Code d'autorisation Google refusé.") from exc

    except (
        requests.RequestException,
        ServerError,
        TemporarilyUnavailableError,
        # Réponse sans jeton ni erreur lisible, comme une page d'erreur HTML.
        MissingTokenError,
    ) as exc:
        raise GoogleServiceUnavailableError("Impossible d'échanger le code avec Google.") from exc

    except Warning as exc:
        # oauthlib lève un Warning dès que les autorisations accordées
        # diffèrent de celles demandées, en moins comme en plus.
        granted_scopes = getattr(exc, "new_scope", None)

        if granted_scopes is None:
            raise

        missing_scopes = get_missing_scopes(granted_scopes)

        if missing_scopes:
            raise MissingGoogleScopesError(missing_scopes) from exc

        # Seulement des autorisations en plus : le jeton est valide, mais
        # oauthlib ne l'a pas enregistré dans la session.
        flow.oauth2session.token = exc.token

    credentials = flow.credentials

    granted_scopes = credentials.granted_scopes

    if granted_scopes is None:
        granted_scopes = flow.oauth2session.token.get("scope", GOOGLE_SCOPES)

    missing_scopes = get_missing_scopes(granted_scopes)

    if missing_scopes:
        raise MissingGoogleScopesError(missing_scopes)

    return credentials


def get_missing_scopes(granted_scopes: list[str]) -> set[str]:
    return set(GOOGLE_SCOPES) - set(granted_scopes)


def get_google_authorization_url() -> tuple[str, str, str, str]:
    flow = get_google_flow()

    nonce = secrets.token_urlsafe(32)

    authorization_url, state = flow.authorization_url(
        access_type="offline",
        prompt="consent",
        nonce=nonce,
    )

    return authorization_url, state, flow.code_verifier, nonce


def verify_google_id_token(
    credentials: Credentials,
    nonce: str,
) -> RemoteAccountData:

    if not credentials.id_token:
        raise InvalidGoogleTokenError("ID token manquant.")

    try:
        payload = id_token.verify_oauth2_token(
            credentials.id_token,
            Request(),
            audience=settings.GOOGLE_CLIENT_ID,
        )

    except TransportError as exc:
        raise GoogleServiceUnavailableError(
            "Impossible de récupérer les clés publiques de Google."
        ) from exc

    except (ValueError, GoogleAuthError) as exc:
        raise InvalidGoogleTokenError("ID token Google invalide.") from exc

    if not nonce or payload.get("nonce") != nonce:
        raise InvalidGoogleTokenError("Nonce invalide.")

    if not payload.get("sub"):
        raise InvalidGoogleTokenError("Identifiant Google manquant.")

    if not payload.get("email"):
        raise InvalidGoogleTokenError("Adresse courriel manquante.")

    if payload.get("email_verified") is not True:
        raise InvalidGoogleTokenError("Adresse courriel non vérifiée.")

    return {
        "remote_account_id": payload["sub"],
        "email": payload["email"],
    }


def get_google_credentials(account: CalendarAccount) -> Credentials:
    if account.provider != CalendarProvider.GOOGLE:
        raise ValueError("Le fournisseur doit être Google.")

    refresh_token = account.get_credential(CalendarCredentialName.REFRESH_TOKEN)

    return Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri=GOOGLE_TOKEN_URI,
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        scopes=GOOGLE_SCOPES,
    )
