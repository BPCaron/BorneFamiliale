from django.db import IntegrityError, transaction

from calendars.exceptions import (
    CalendarAccountAlreadyLinkedError,
    CalendarAccountEmailConflictError,
)
from calendars.models import (
    CalendarAccount,
    CalendarCredentialName,
    CalendarProvider,
)

from .types import RemoteAccountData


def _validate_account_data(account_data: RemoteAccountData) -> None:
    if not account_data.get("remote_account_id"):
        raise ValueError("L'identifiant externe est obligatoire.")

    if not account_data.get("email"):
        raise ValueError("L'adresse courriel est obligatoire.")


@transaction.atomic
def _get_or_create_account(
    user,
    provider: CalendarProvider,
    remote_account_id: str,
    email: str,
) -> CalendarAccount:

    account, created = CalendarAccount.objects.get_or_create(
        provider=provider,
        remote_account_id=remote_account_id,
        defaults={
            "user": user,
            "email": email,
            "is_active": True,
        },
    )

    if account.user_id != user.pk:
        raise CalendarAccountAlreadyLinkedError(
            "Ce compte est déjà associé à un autre utilisateur."
        )

    if not created:
        account.email = email
        account.is_active = True
        account.save(update_fields=["email", "is_active"])

    return account


def _has_email_conflict(
    provider: CalendarProvider,
    remote_account_id: str,
    email: str,
) -> bool:

    return (
        CalendarAccount.objects.filter(
            provider=provider,
            email=email,
        )
        .exclude(
            remote_account_id=remote_account_id,
        )
        .exists()
    )


@transaction.atomic
def connect_google_account(
    user,
    account_data: RemoteAccountData,
    refresh_token: str,
) -> CalendarAccount:

    if not refresh_token:
        raise ValueError("Le refresh token est obligatoire.")

    _validate_account_data(account_data)

    provider = CalendarProvider.GOOGLE
    remote_account_id = account_data["remote_account_id"]
    email = account_data["email"]

    try:
        account = _get_or_create_account(
            user=user,
            provider=provider,
            remote_account_id=remote_account_id,
            email=email,
        )

    except IntegrityError as exc:
        if _has_email_conflict(
            provider=provider,
            remote_account_id=remote_account_id,
            email=email,
        ):
            raise CalendarAccountEmailConflictError(
                "Cette adresse courriel est déjà associée à un autre compte Google."
            ) from exc

        raise

    account.set_credential(
        CalendarCredentialName.REFRESH_TOKEN,
        refresh_token,
    )

    return account
