from collections.abc import Iterator
from contextlib import contextmanager
from urllib.parse import quote

from google.auth.exceptions import RefreshError
from googleapiclient.discovery import Resource, build
from googleapiclient.http import HttpRequest

from calendars.exceptions import GoogleAuthorizationRevokedError
from calendars.models import CalendarAccount

from .google_oauth import get_google_credentials
from .types import RemoteCalendarData

GOOGLE_CALENDAR_API_URL = "https://www.googleapis.com/calendar/v3/calendars"


def get_client(account: CalendarAccount) -> Resource:
    credentials = get_google_credentials(account)

    return build(
        serviceName="calendar",
        version="v3",
        credentials=credentials,
    )


@contextmanager
def _detect_revoked_access(account: CalendarAccount) -> Iterator[None]:
    """
    Distingue un accès perdu d'une panne passagère.

    Google répond « invalid_grant » quand l'accès est révoqué ou que le refresh
    token est expiré. Réessayer ne sert alors à rien. Toute autre erreur est
    relancée telle quelle.
    """
    try:
        yield
    except RefreshError as exc:
        details = exc.args[1] if len(exc.args) > 1 else None

        if isinstance(details, dict) and details.get("error") == "invalid_grant":
            raise GoogleAuthorizationRevokedError(
                f"Accès Google révoqué ou expiré pour « {account.effective_name} » : "
                "reconnectez le compte à partir de /google/connect/."
            ) from exc

        raise


def get_calendars(
    account: CalendarAccount,
    page_size: int = 100,
) -> list[RemoteCalendarData]:

    client = get_client(account)
    resource = client.calendarList()

    request = resource.list(
        maxResults=page_size,
        showHidden=True,
    )

    with _detect_revoked_access(account):
        return [_normalize_calendar(calendar) for calendar in _paginate(resource, request)]


def _normalize_calendar(calendar: dict) -> RemoteCalendarData:
    remote_id = calendar["id"]

    return {
        "id": remote_id,
        "name": calendar.get("summaryOverride") or calendar["summary"],
        "url": f"{GOOGLE_CALENDAR_API_URL}/{quote(remote_id, safe='')}",
        "components": ["VEVENT"],
    }


def _paginate(
    resource: Resource,
    request: HttpRequest,
) -> Iterator[dict]:

    while request is not None:
        response = request.execute()

        yield from response["items"]

        request = resource.list_next(
            previous_request=request,
            previous_response=response,
        )
