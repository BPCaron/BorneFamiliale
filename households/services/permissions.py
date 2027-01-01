from django.core.exceptions import PermissionDenied

from households.models import HouseholdMember, HouseholdRole


def get_active_membership(
    *,
    actor,
) -> HouseholdMember:

    if not actor.is_authenticated or not actor.is_active or actor.pk is None:
        raise PermissionDenied("Utilisateur non autorisé.")

    try:
        return HouseholdMember.objects.select_related("household").get(
            household__is_active=True,
            user=actor,
            is_active=True,
        )

    except HouseholdMember.DoesNotExist as exc:
        raise PermissionDenied("Vous ne disposez pas d'un accès actif à ce foyer.") from exc


def require_household_role(
    *,
    actor,
    allowed_roles: set[HouseholdRole],
) -> HouseholdMember:

    membership = get_active_membership(actor=actor)

    if membership.role not in allowed_roles:
        raise PermissionDenied("Votre rôle ne permet pas cette opération.")

    return membership
