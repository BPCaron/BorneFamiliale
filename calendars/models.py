from django.db import models
from django.core.validators import RegexValidator
from django.conf import settings


hex_color_validator = RegexValidator(
    regex=r"\A#[0-9A-Fa-f]{6}\Z",
    message="La couleur doit être au format #RRGGBB.",
)

class CalendarProvider(models.TextChoices):
    ICLOUD = "icloud", "iCloud"
    GOOGLE = "google", "Google Calendar"

class CalendarAccount(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="calendar_accounts",
    )
    provider = models.CharField(
        max_length=20,
        choices=CalendarProvider.choices,
    )
    email = models.EmailField(max_length=254)
    display_name = models.CharField(max_length=200, blank=True, default='')
    is_active = models.BooleanField(default=True, verbose_name="Est actif")
    last_sync = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "email"],
                name="unique_account"
            )
        ]

    def __str__(self):
        return self.effective_name

    @property
    def effective_name(self):
        return (
                self.display_name.strip()
                or f"{self.get_provider_display()} - {self.email}"
        )

class Calendar(models.Model):
    calendar_account = models.ForeignKey(
        CalendarAccount,
        on_delete=models.CASCADE,
        related_name="calendars"
    )
    remote_id = models.CharField(max_length=200)
    name = models.CharField(max_length=200, verbose_name="Nom du calendrier")
    display_name = models.CharField(max_length=200, blank=True, default='', verbose_name="Nom d'affichage du calendrier")
    url = models.URLField(max_length=500)
    components = models.JSONField(default=list)
    is_active = models.BooleanField(default=True, verbose_name="Est actif")
    last_sync = models.DateTimeField(null=True, blank=True, verbose_name="Dernière synchronisation")
    color = models.CharField(
        max_length=7,
        default="#CBD5E1",
        validators=[hex_color_validator],
        verbose_name="Couleur des événements"
    )

    text_color = models.CharField(
        max_length=7,
        blank=True,
        default="",
        validators=[hex_color_validator],
        verbose_name="Couleur des textes"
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
        return (self.display_name or "").strip() or self.name

class Event(models.Model):
    calendar = models.ForeignKey(Calendar, related_name="events", on_delete=models.CASCADE)
    uid = models.CharField(max_length=260)
    title = models.CharField(max_length=200, blank=True, default='')
    location = models.CharField(max_length=200, blank=True, default='')
    description = models.TextField(blank=True, default='')
    start = models.DateTimeField(null=True, blank=True)
    end = models.DateTimeField(null=True, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_all_day = models.BooleanField(default=False)
    is_recurring = models.BooleanField(default=False)
    rrule = models.TextField(blank=True, default='')
    recurrence_id = models.CharField(max_length=200, blank=True, default='')
    remote_url = models.URLField(max_length=500)
    raw_data = models.TextField()
    etag = models.CharField(max_length=200, blank=True, default='')

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["calendar", "uid", "recurrence_id"],
                name="unique_event"
            )
        ]

    def __str__(self):
        return self.title