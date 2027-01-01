from django.conf import settings
from django.db import models

from core.models import BaseModel
from core.validators import hex_color_validator, validate_timezone


class HouseholdRole(models.TextChoices):
    OWNER = "owner", "Propriétaire"
    ADMIN = "admin", "Administrateur"
    MEMBER = "member", "Membre"
    VIEWER = "viewer", "Observateur"


class Household(BaseModel):
    name = models.CharField(
        verbose_name="Nom du foyer",
        max_length=100,
    )

    timezone = models.CharField(
        verbose_name="Fuseau horaire",
        max_length=100,
        default=settings.TIME_ZONE,
        validators=[validate_timezone],
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="Est actif",
    )

    class Meta:
        verbose_name = "Foyer"
        verbose_name_plural = "Foyers"
        ordering = ["name", "id"]

        constraints = [
            models.UniqueConstraint(
                models.Value(1),
                name="unique_household_per_installation",
            ),
        ]

    def __str__(self):
        return self.name


class HouseholdMember(BaseModel):
    household = models.ForeignKey(
        Household,
        on_delete=models.CASCADE,
        related_name="members",
        verbose_name="Foyer",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="household_memberships",
        null=True,
        blank=True,
        verbose_name="Utilisateur",
    )

    display_name = models.CharField(
        verbose_name="Nom d'affichage",
        max_length=100,
    )

    role = models.CharField(
        verbose_name="Rôle",
        max_length=20,
        choices=HouseholdRole.choices,
        default=HouseholdRole.MEMBER,
    )

    color = models.CharField(
        verbose_name="Couleur",
        max_length=7,
        default="#CBD5E1",
        validators=[hex_color_validator],
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="Est actif",
    )

    class Meta:
        verbose_name = "Membre du foyer"
        verbose_name_plural = "Membres du foyer"
        ordering = ["display_name", "id"]

        constraints = [
            models.UniqueConstraint(
                fields=["household", "user"],
                condition=models.Q(user__isnull=False),
                name="unique_user_per_household",
            ),
            models.UniqueConstraint(
                fields=["household"],
                condition=models.Q(role=HouseholdRole.OWNER),
                name="unique_owner_per_household",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(
                        role__in=[
                            HouseholdRole.OWNER,
                            HouseholdRole.ADMIN,
                        ]
                    )
                    | models.Q(user__isnull=False)
                ),
                name="household_privileged_role_requires_user",
            ),
            models.CheckConstraint(
                condition=(~models.Q(role=HouseholdRole.OWNER) | models.Q(is_active=True)),
                name="household_owner_must_be_active",
            ),
            models.CheckConstraint(
                condition=models.Q(role__in=HouseholdRole.values),
                name="household_member_valid_role",
            ),
        ]

    def __str__(self):
        return f"{self.display_name} - {self.household.name}"
