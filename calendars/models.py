from django.conf import settings
from django.db import models

from core.models import BaseModel
from core.validators import hex_color_validator

from .services.crypto import decrypt, encrypt

# Hiérarchie des modèles :
#   User → CalendarAccount → Calendar → Event
#                         └→ CalendarCredential (secrets chiffrés)


class CalendarProvider(models.TextChoices):
    """
    Services de calendrier connus. Chacun doit avoir sa classe dans
    services/providers/registry.py pour être synchronisé.
    """

    ICLOUD = "icloud", "iCloud"
    GOOGLE = "google", "Google Calendar"


class CalendarCredentialName(models.TextChoices):
    """Types de secrets permis. Toujours utiliser ces constantes."""

    PASSWORD = "password", "Mot de passe"
    REFRESH_TOKEN = "refresh_token", "Refresh token"


class CalendarAccount(models.Model):
    """Compte d'un membre de la famille chez un fournisseur."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="calendar_accounts",
    )
    provider = models.CharField(
        max_length=20,
        choices=CalendarProvider.choices,
    )
    # Sert aussi d'identifiant de connexion chez le fournisseur.
    email = models.EmailField(max_length=254)
    display_name = models.CharField(max_length=200, blank=True, default="")
    # Un compte inactif est ignoré par la synchronisation.
    is_active = models.BooleanField(default=True, verbose_name="Est actif")
    # Avance seulement si tous les calendriers du compte ont réussi.
    last_sync = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    remote_account_id = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Identifiant externe du compte",
    )

    class Meta:
        verbose_name = "Compte de calendrier"
        verbose_name_plural = "Comptes de calendriers"
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "email"],
                name="unique_account",
            ),
            models.UniqueConstraint(
                fields=["provider", "remote_account_id"],
                condition=models.Q(remote_account_id__isnull=False),
                name="unique_remote_account",
            ),
        ]

    def __str__(self):
        return self.effective_name

    def set_credential(self, name: str, value: str) -> None:
        """Chiffre et enregistre un secret, en remplaçant l'ancien s'il existe."""
        # Lève un ValueError si le nom n'est pas dans CalendarCredentialName.
        name = CalendarCredentialName(name)

        if not value:
            raise ValueError("La valeur de l'identifiant ne peut pas être vide.")

        self.credentials.update_or_create(
            name=name,
            defaults={
                "encrypted_value": encrypt(value),
            },
        )

    def get_credential(self, name: str) -> str:
        """
        Renvoie un secret déchiffré, ou lève un ValueError s'il est absent.

        Ne jamais journaliser ni afficher la valeur renvoyée.
        """
        name = CalendarCredentialName(name)

        try:
            credential = self.credentials.get(name=name)
        except CalendarCredential.DoesNotExist:
            raise ValueError(
                f"L'identifiant '{name}' est absent pour le compte '{self.effective_name}'."
            ) from None

        return credential.get_value()

    @property
    def effective_name(self):
        """Nom choisi par la famille, sinon « Fournisseur - courriel »."""
        return self.display_name.strip() or f"{self.get_provider_display()} - {self.email}"


class Calendar(models.Model):
    """
    Calendrier copié du fournisseur.

    remote_id, name, url et components sont écrasés à chaque synchronisation.
    display_name, is_active, color et text_color sont des réglages locaux que
    la synchronisation ne touche jamais.
    """

    calendar_account = models.ForeignKey(
        CalendarAccount, on_delete=models.CASCADE, related_name="calendars"
    )
    remote_id = models.CharField(max_length=200)
    name = models.CharField(max_length=200, verbose_name="Nom du calendrier")
    display_name = models.CharField(
        max_length=200, blank=True, default="", verbose_name="Nom d'affichage du calendrier"
    )
    url = models.URLField(max_length=500)
    # Contenu accepté : "VEVENT" (événements), "VTODO" (rappels).
    components = models.JSONField(default=list)
    # Un calendrier inactif n'est ni synchronisé ni affiché. Utile pour masquer
    # la deuxième copie d'un calendrier partagé.
    is_active = models.BooleanField(default=True, verbose_name="Est actif")
    last_sync = models.DateTimeField(null=True, blank=True, verbose_name="Dernière synchronisation")
    color = models.CharField(
        max_length=7,
        default="#CBD5E1",
        validators=[hex_color_validator],
        verbose_name="Couleur des événements",
    )

    # Vide = noir ou blanc, choisi par l'interface selon la couleur de fond.
    text_color = models.CharField(
        max_length=7,
        blank=True,
        default="",
        validators=[hex_color_validator],
        verbose_name="Couleur des textes",
    )

    def __str__(self):
        return self.effective_name

    class Meta:
        verbose_name = "Calendrier"
        verbose_name_plural = "Calendriers"

        constraints = [
            models.UniqueConstraint(
                fields=["calendar_account", "remote_id"],
                name="unique_calendar_per_account",
            )
        ]

    @property
    def effective_name(self):
        """Nom personnalisé s'il existe, sinon celui du fournisseur."""
        return (self.display_name or "").strip() or self.name


class EventData(models.Model):
    title = models.CharField(max_length=200, blank=True, default="")
    location = models.CharField(max_length=200, blank=True, default="")
    description = models.TextField(blank=True, default="")
    # Événement avec heures : start / end. Journée entière : start_date /
    # end_date, où la fin est exclue. Une seule des deux paires est remplie.
    start = models.DateTimeField(null=True, blank=True)
    end = models.DateTimeField(null=True, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_all_day = models.BooleanField(default=False)

    class Meta:
        abstract = True
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        is_all_day=False,
                        start_date__isnull=True,
                        end_date__isnull=True,
                        start__isnull=False,
                        end__isnull=False,
                    )
                )
                | (
                    models.Q(
                        is_all_day=True,
                        start__isnull=True,
                        end__isnull=True,
                        start_date__isnull=False,
                        end_date__isnull=False,
                    )
                ),
                name="%(app_label)s_%(class)s_valid_dates",
            ),
            models.CheckConstraint(
                condition=(models.Q(is_all_day=True, end_date__gt=models.F("start_date")))
                | (models.Q(is_all_day=False, end__gte=models.F("start"))),
                name="%(app_label)s_%(class)s_valid_range",
            ),
        ]

    def __str__(self):
        return self.title


class Event(EventData):
    """
    Copie locale d'un événement du fournisseur (miroir en lecture seule).

    Une série récurrente occupe UNE ligne, et chacune de ses occurrences
    modifiées en occupe une autre. Les autres occurrences sont calculées à la
    demande par services/recurrence.py.
    """

    calendar = models.ForeignKey(Calendar, related_name="events", on_delete=models.CASCADE)
    # Identifiant iCalendar, partagé par une série et ses exceptions.
    uid = models.CharField(max_length=260)
    # Vrai pour la série elle-même, faux pour ses occurrences modifiées.
    is_recurring = models.BooleanField(default=False)
    rrule = models.TextField(blank=True, default="")
    # Date d'origine de l'occurrence modifiée. Vide pour tout le reste.
    recurrence_id = models.CharField(max_length=200, blank=True, default="")
    # Adresse de la ressource .ics, commune à une série et ses exceptions.
    remote_url = models.URLField(max_length=500)
    # Texte iCalendar complet, nécessaire au calcul des récurrences.
    raw_data = models.TextField()
    # Version chez le fournisseur : identique = rien à mettre à jour.
    etag = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        constraints = [
            *EventData.Meta.constraints,
            models.UniqueConstraint(
                fields=["calendar", "uid", "recurrence_id"], name="unique_event"
            ),
        ]


class EventOccurrence(BaseModel, EventData):
    """
    Représentation locale d'une occurrence affichable.

    Chaque événement ponctuel ou occurrence d'une série possède
    sa propre ligne, indépendamment du fournisseur.
    """

    calendar = models.ForeignKey(
        Calendar,
        on_delete=models.CASCADE,
        related_name="occurrences",
    )

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="occurrences",
        null=True,
        blank=True,
    )
    remote_event_id = models.TextField(
        verbose_name="Identifiant distant de l'événement",
    )
    remote_occurrence_id = models.TextField(
        blank=True,
        default="",
        verbose_name="Identifiant distant de l'occurrence",
    )

    @property
    def is_recurring(self) -> bool:
        return bool(self.remote_occurrence_id)

    class Meta:
        constraints = [
            *EventData.Meta.constraints,
            models.UniqueConstraint(
                fields=["calendar", "remote_event_id", "remote_occurrence_id"],
                name="unique_event_occurrence",
            ),
        ]
        indexes = [
            models.Index(
                fields=["calendar", "start"],
                name="occ_calendar_start_idx",
            ),
            models.Index(
                fields=["calendar", "start_date"],
                name="occ_calendar_date_idx",
            ),
        ]


class CalendarCredential(models.Model):
    """
    Secret chiffré d'un compte, une ligne par type de secret.

    Table séparée de CalendarAccount pour qu'un secret ne soit jamais exposé
    par accident avec les données du compte.
    """

    calendar_account = models.ForeignKey(
        CalendarAccount, on_delete=models.CASCADE, related_name="credentials"
    )
    name = models.CharField(
        max_length=100,
        choices=CalendarCredentialName.choices,
    )
    # editable=False : n'apparaît dans aucun formulaire.
    encrypted_value = models.TextField(editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["calendar_account", "name"], name="unique_calendar_credential"
            )
        ]

    def set_value(self, value: str) -> None:
        """Chiffre la valeur en mémoire, sans appeler save()."""
        self.encrypted_value = encrypt(value)

    def get_value(self) -> str:
        """Déchiffre la valeur. Lève InvalidToken si la clé a changé."""
        return decrypt(self.encrypted_value)

    def __str__(self):
        return f"{self.calendar_account.effective_name} - {self.name}"
