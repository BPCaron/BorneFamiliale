import caldav
from calendars.models import (
    Calendar,
    CalendarAccount,
    CalendarProvider,
    CalendarCredentialName,
)
from calendars.services.ical_parser import parse_ical_resource


ICLOUD_CALDAV_URL = "https://caldav.icloud.com/"


def get_client(account: CalendarAccount):
    """
    Prépare la connexion CalDAV avec les identifiants du compte.

    À utiliser avec "with", qui ferme la connexion à la fin.
    """
    if account.provider != CalendarProvider.ICLOUD:
        raise ValueError("Le fournisseur doit être iCloud.")

    password = account.get_credential(
        CalendarCredentialName.PASSWORD
    )

    return caldav.get_davclient(
        url=ICLOUD_CALDAV_URL,
        username=account.email,
        password=password,
        # Adapte la bibliothèque aux particularités du serveur d'Apple.
        features="icloud",
    )



def get_calendars(account: CalendarAccount):
    """Liste les calendriers du compte, listes de rappels comprises."""
    with get_client(account) as client:
        # Le « principal » est l'utilisateur connecté, au sens de CalDAV.
        principal = client.principal()
        calendars = principal.calendars()
        all_calendars = []
        for cal in calendars:
            calendar = {
                'name': cal.name,
                'id': cal.id,
                'url': str(cal.url),
                'components': cal.get_supported_components(),
            }
            all_calendars.append(calendar)

        return all_calendars


def get_events(calendar: Calendar):
    """Récupère tous les événements d'un calendrier, au format du modèle Event."""
    with get_client(calendar.calendar_account) as client:
        principal = client.principal()
        remote_calendar = principal.calendar(
            cal_id=calendar.remote_id
        )

        # Pas de filtre de date : la synchronisation supprime tout ce qui est
        # absent de cette réponse. expand=False garde les séries intactes.
        events = remote_calendar.search(
            event=True,
            expand=False,
        )

        formatted_events = []
        for event in events:
            # extend et non append : une ressource peut donner plusieurs
            # événements (une série et ses occurrences modifiées).
            formatted_events.extend(
                parse_ical_resource(raw_data=event.data, remote_url=str(event.url), etag=event.etag)
            )


        return formatted_events




