"""Gestion des profils du foyer unique de la borne."""

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from households.models import Household, HouseholdMember, HouseholdRole

from .permissions import get_active_membership, require_household_role


def _membership_for_write(*, actor, allowed_roles=None) -> HouseholdMember:
    # Ordre commun à toutes les écritures : foyer, autorisations, puis cible.
    # SQLite s'appuie sur la transaction et les contraintes de la base.
    if not Household.objects.select_for_update().filter(is_active=True).exists():
        raise PermissionDenied("Aucun foyer actif.")
    if allowed_roles is None:
        membership = get_active_membership(actor=actor)
    else:
        membership = require_household_role(actor=actor, allowed_roles=allowed_roles)
    if not get_user_model().objects.filter(pk=membership.user_id, is_active=True).exists():
        raise PermissionDenied("Compte inactif.")
    return membership


def _manager(actor) -> HouseholdMember:
    return _membership_for_write(
        actor=actor, allowed_roles={HouseholdRole.OWNER, HouseholdRole.ADMIN}
    )


def _target(membership, member, *, include_inactive=False) -> HouseholdMember:
    profiles = HouseholdMember.objects.select_for_update().filter(
        household_id=membership.household_id
    )
    if not include_inactive:
        profiles = profiles.filter(is_active=True)
    return profiles.get(pk=member.pk)


def _active_user(user):
    User = get_user_model()
    if not isinstance(user, User) or user.pk is None or user._state.adding:
        raise ValidationError("Un compte enregistré est requis.")
    try:
        return User.objects.select_for_update().get(pk=user.pk, is_active=True)
    except User.DoesNotExist as exc:
        raise ValidationError("Le compte doit exister et être actif.") from exc


def _save(member, *fields):
    member.full_clean()
    member.save(update_fields=[*fields, "updated_at"])
    return member


@transaction.atomic
def add_household_member(
    *,
    actor,
    display_name: str,
    role: HouseholdRole = HouseholdRole.MEMBER,
    user=None,
    color: str = "#CBD5E1",
) -> HouseholdMember:
    membership = _manager(actor)
    if role == HouseholdRole.OWNER:
        raise PermissionDenied("Utilisez le transfert de propriété pour nommer un propriétaire.")
    if role == HouseholdRole.ADMIN and membership.role != HouseholdRole.OWNER:
        raise PermissionDenied("Seul le propriétaire peut nommer un administrateur.")
    member = HouseholdMember(
        household=membership.household,
        user=_active_user(user) if user is not None else None,
        display_name=display_name.strip(),
        role=role,
        color=color,
    )
    member.full_clean()
    member.save()
    return member


@transaction.atomic
def update_household_member(
    *,
    actor,
    member: HouseholdMember,
    display_name: str | None = None,
    color: str | None = None,
    role: HouseholdRole | None = None,
) -> HouseholdMember:
    membership = _membership_for_write(actor=actor)
    member = _target(membership, member)
    is_owner = membership.role == HouseholdRole.OWNER
    if membership.pk == member.pk:
        if role is not None and role != member.role:
            raise PermissionDenied("Vous ne pouvez pas modifier votre propre rôle.")
    elif not is_owner:
        if membership.role != HouseholdRole.ADMIN:
            raise PermissionDenied("Vous ne pouvez pas modifier un autre membre.")
        if member.role in {HouseholdRole.OWNER, HouseholdRole.ADMIN}:
            raise PermissionDenied("Vous ne pouvez pas modifier ce membre.")
    if role == HouseholdRole.OWNER and member.role != HouseholdRole.OWNER:
        raise PermissionDenied("Utilisez le transfert de propriété.")
    if role == HouseholdRole.ADMIN and role != member.role and not is_owner:
        raise PermissionDenied("Seul le propriétaire peut nommer un administrateur.")

    updated_fields = []
    if display_name is not None:
        member.display_name = display_name.strip()
        updated_fields.append("display_name")
    if color is not None:
        member.color = color
        updated_fields.append("color")
    if role is not None:
        member.role = role
        updated_fields.append("role")
    if updated_fields:
        _save(member, *updated_fields)
    return member


def _validate_member_status_change(membership: HouseholdMember, member: HouseholdMember) -> None:
    if membership.pk == member.pk:
        raise PermissionDenied("Vous ne pouvez pas modifier votre propre statut.")
    if member.role == HouseholdRole.OWNER:
        raise PermissionDenied("Le propriétaire ne peut pas être désactivé.")
    if member.role == HouseholdRole.ADMIN and membership.role != HouseholdRole.OWNER:
        raise PermissionDenied("Seul le propriétaire peut modifier le statut d'un administrateur.")


@transaction.atomic
def _set_household_member_active(
    *, actor, member: HouseholdMember, active: bool
) -> HouseholdMember:
    membership = _manager(actor)
    member = _target(membership, member, include_inactive=True)
    _validate_member_status_change(membership, member)
    if member.is_active == active:
        return member
    member.is_active = active
    return _save(member, "is_active")


def deactivate_household_member(*, actor, member: HouseholdMember) -> HouseholdMember:
    return _set_household_member_active(actor=actor, member=member, active=False)


def reactivate_household_member(*, actor, member: HouseholdMember) -> HouseholdMember:
    return _set_household_member_active(actor=actor, member=member, active=True)


@transaction.atomic
def transfer_household_ownership(*, actor, member: HouseholdMember) -> HouseholdMember:
    """Le propriétaire sortant reste administrateur. Retourne le nouveau propriétaire."""
    owner = _membership_for_write(actor=actor, allowed_roles={HouseholdRole.OWNER})
    successor = _target(owner, member)
    if successor.pk == owner.pk:
        raise PermissionDenied("Choisissez un autre membre du foyer.")
    if successor.user_id is None:
        raise ValidationError("Le nouveau propriétaire doit avoir un compte.")
    _active_user(successor.user)

    # Libérer la place unique avant la promotion. Toute erreur annule les deux écritures.
    owner.role = HouseholdRole.ADMIN
    _save(owner, "role")
    successor.role = HouseholdRole.OWNER
    return _save(successor, "role")


@transaction.atomic
def link_household_member(*, actor, member: HouseholdMember, user) -> HouseholdMember:
    """Associe explicitement un compte à un profil actif sans changer son rôle."""
    membership = _manager(actor)
    member = _target(membership, member)
    if member.role not in {HouseholdRole.MEMBER, HouseholdRole.VIEWER}:
        raise PermissionDenied("Ce profil privilégié ne peut pas être associé ici.")
    if member.user_id is not None:
        raise ValidationError("Ce profil est déjà associé à un compte.")
    candidate = _active_user(user)
    if HouseholdMember.objects.filter(
        household_id=membership.household_id, user=candidate
    ).exists():
        raise ValidationError("Ce compte est déjà associé à un profil du foyer.")
    member.user = candidate
    return _save(member, "user")
