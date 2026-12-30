from .providers.registry import get_provider
from calendars.models import Calendar, Event, CalendarAccount
from django.db import transaction
from django.utils import timezone

import logging

logger = logging.getLogger(__name__)

# Synchronisation, indépendante du fournisseur :
#
#   sync_all → sync_account → sync_calendars, puis sync_events par calendrier
#
# Politique de suppression :
#   panne (exception)   rien n'est supprimé
#   réponse vide        calendriers conservés, événements supprimés
#
# La différence vient des réglages locaux (couleur, nom, activation) : un
# calendrier supprimé les perdrait, alors qu'un événement se recopie.

def sync_calendars(account: CalendarAccount):
    """Met à jour la liste des calendriers d'un compte."""
    provider = get_provider(account.provider)
    remote_calendars = provider.get_calendars(account)

    if not remote_calendars and account.calendars.exists():
        raise ValueError(
            "Réponse distante vide : synchronisation annulée "
            "pour protéger les calendriers locaux."
        )

    remote_calendar_ids = []

    # Tout ou rien : une erreur en cours de route annule l'ensemble.
    with transaction.atomic():
        for remote_calendar in remote_calendars:
            remote_calendar_ids.append(remote_calendar['id'])
            calendar, created = Calendar.objects.update_or_create(
                remote_id=remote_calendar['id'],
                calendar_account=account,
                # Seulement les données du fournisseur. Ne jamais ajouter ici
                # is_active, color, text_color ou display_name.
                defaults={
                    'name': remote_calendar['name'],
                    'url': remote_calendar['url'],
                    'components': remote_calendar['components'],
                }
            )

        # Calendriers supprimés chez le fournisseur.
        account.calendars.exclude(
            remote_id__in=remote_calendar_ids
        ).delete()

def sync_events(calendar: Calendar, force=False):
    """
    Rend les événements locaux identiques à ceux du fournisseur.

    force=True met à jour même les événements dont l'ETag n'a pas changé. Il
    ne modifie pas la politique de suppression.
    """
    provider = get_provider(calendar.calendar_account.provider)
    remote_events = provider.get_events(calendar)

    # Les événements sont un miroir du fournisseur : une réponse vide est
    # acceptée. Une panne lève une exception avant d'arriver ici.
    if not remote_events and calendar.events.exists():
        logger.warning(
            "Réponse distante vide pour le calendrier %s : "
            "suppression des événements locaux.",
            calendar.name,
        )

    synced_ids = []

    with transaction.atomic():
        # Une seule requête, puis un dictionnaire pour retrouver chaque
        # événement sans interroger la base à chaque tour.
        local_events = {
            (event.uid, event.recurrence_id): event
            for event in calendar.events.all()
        }
        for remote_event in remote_events:
            key = (remote_event["uid"], remote_event["recurrence_id"])
            local_event = local_events.get(key)
            if local_event:
                # Même ETag = même version : aucune écriture nécessaire.
                if force or not remote_event["etag"] or local_event.etag != remote_event["etag"]:
                    for field, value in remote_event.items():
                        setattr(local_event, field, value)
                    local_event.save()
            else:
                local_event = Event.objects.create(
                    calendar=calendar,
                    **remote_event
                )
            synced_ids.append(local_event.id)
        # Ce qui n'a pas été reçu n'existe plus chez le fournisseur.
        calendar.events.exclude(id__in=synced_ids).delete()
        calendar.last_sync = timezone.now()
        calendar.save(update_fields=["last_sync"])

def sync_account(account: CalendarAccount, force: bool = False):
    """
    Synchronise un compte. L'échec d'un calendrier n'arrête pas les autres.

    Si la liste des calendriers est inaccessible, l'exception remonte.
    """
    sync_calendars(account)
    success = []
    failed = []
    calendars = account.calendars.filter(is_active=True)
    for calendar in calendars:
        # Ignore les listes de rappels, qui ne contiennent que des VTODO.
        if "VEVENT" in calendar.components:
            try:
                sync_events(calendar, force=force)
                success.append({
                    "id": calendar.id,
                    "name": calendar.name,
                    "type": "calendar",
                })
            except Exception:
                logger.exception(
                    "Échec de synchronisation du calendrier %s",
                    calendar.name
                )
                failed.append({
                    "id": calendar.id,
                    "name": calendar.name,
                    "type": "calendar",
                })
    if not failed:
        account.last_sync = timezone.now()
        account.save(update_fields=["last_sync"])

    return {
        "success": success,
        "failed": failed,
    }


def sync_all(force: bool = False):
    """
    Synchronise tous les comptes actifs. La panne d'un compte n'arrête pas
    les autres.
    """
    success = []
    failed = []

    accounts = CalendarAccount.objects.filter(is_active=True)

    for account in accounts:
        try:
            result = sync_account(account, force=force)
            success.extend(result["success"])
            failed.extend(result["failed"])
        except Exception:
            logger.exception(
                "Échec de synchronisation du compte %s",
                account.effective_name,
            )
            failed.append({
                "id": account.id,
                "name": account.effective_name,
                "type": "account",
            })

    return {
        "success": success,
        "failed": failed,
    }
