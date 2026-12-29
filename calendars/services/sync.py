from .icloud import get_calendars, get_events
from calendars.models import Calendar, Event, CalendarAccount
from django.db import transaction
from django.utils import timezone

import logging

logger = logging.getLogger(__name__)

def sync_calendars(account: CalendarAccount):
    icloud_calendars = get_calendars(account)
    icloud_calendars_list = []

    with transaction.atomic():
        for icloud_calendar in icloud_calendars:
            icloud_calendars_list.append(icloud_calendar['id'])
            calendar, created = Calendar.objects.update_or_create(
                remote_id=icloud_calendar['id'],
                calendar_account=account,
                defaults={
                    'name': icloud_calendar['name'],
                    'url': icloud_calendar['url'],
                    'components': icloud_calendar['components'],
                }
            )

        account.calendars.exclude(
            remote_id__in=icloud_calendars_list
        ).delete()

def sync_events(calendar: Calendar, force=False):
    icloud_events = get_events(calendar)
    synced_ids = []

    with transaction.atomic():
        local_events = {
            (event.uid, event.recurrence_id): event
            for event in calendar.events.all()
        }
        for icloud_event in icloud_events:
            key = (icloud_event["uid"], icloud_event["recurrence_id"])
            local_event = local_events.get(key)
            if local_event:
                if force or not icloud_event["etag"] or local_event.etag != icloud_event["etag"]:
                    for field, value in icloud_event.items():
                        setattr(local_event, field, value)
                    local_event.save()
            else:
                local_event = Event.objects.create(
                    calendar=calendar,
                    **icloud_event
                )
            synced_ids.append(local_event.id)
        calendar.events.exclude(id__in=synced_ids).delete()
        calendar.last_sync = timezone.now()
        calendar.save(update_fields=["last_sync"])

def sync_account(account: CalendarAccount, force: bool = False):
    sync_calendars(account)
    success = []
    failed = []
    calendars = account.calendars.filter(is_active=True)
    for calendar in calendars:
        if "VEVENT" in calendar.components:
            try:
                sync_events(calendar, force=force)
                success.append({
                    "id": calendar.id,
                    "name": calendar.name,
                })
            except Exception:
                logger.exception(
                    "Échec de synchronisation du calendrier %s",
                    calendar.name
                )
                failed.append({
                    "id": calendar.id,
                    "name": calendar.name,
                })
    if not failed:
        account.last_sync = timezone.now()
        account.save(update_fields=["last_sync"])

    return {
        "success": success,
        "failed": failed,
    }


def sync_all(force: bool = False):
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
