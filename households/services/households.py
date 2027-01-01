from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction

from households.models import Household, HouseholdMember, HouseholdRole


@transaction.atomic
def create_household(
    *,
    user,
    name: str,
    display_name: str,
    timezone: str = settings.TIME_ZONE,
) -> Household:

    if not user.is_authenticated or not user.is_active or user.pk is None:
        raise ValidationError("Un utilisateur actif est obligatoire.")

    if Household.objects.exists():
        raise ValidationError(
            "Un foyer existe déjà sur cette installation.",
            code="household_exists",
        )

    household = Household(
        name=name.strip(),
        timezone=timezone.strip(),
    )

    household.full_clean()
    household.save()

    owner = HouseholdMember(
        household=household,
        user=user,
        display_name=display_name.strip(),
        role=HouseholdRole.OWNER,
    )

    owner.full_clean()
    owner.save()

    return household


def get_household() -> Household:
    return Household.objects.get()
