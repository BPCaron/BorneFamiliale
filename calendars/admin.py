from django.contrib import admin
from .forms import CalendarCredentialForm
from .models import (
    Calendar,
    CalendarAccount,
    CalendarCredential,
    CalendarCredentialName,
)
from .widgets import ColorInput, OptionalColorInput


class CalendarCredentialInline(admin.TabularInline):
    """Section « Identifiants » dans la fiche d'un compte."""
    model = CalendarCredential
    form = CalendarCredentialForm
    fields = ["name", "new_value"]
    # Aucune ligne vide affichée d'office : on passe par « Ajouter ».
    extra = 0
    # Au plus un identifiant par type.
    max_num = len(CalendarCredentialName.choices)
    verbose_name = "identifiant"
    verbose_name_plural = "identifiants"


@admin.register(CalendarAccount)
class CalendarAccountAdmin(admin.ModelAdmin):
    list_display = ['id', 'effective_name', 'user', 'provider', 'email', 'is_active', "last_sync"]
    list_filter = ["provider", 'is_active']
    search_fields = [
        "email",
        "display_name",
        "user__email",
    ]
    list_editable = ['is_active']
    readonly_fields = ['last_sync', 'created_at']
    ordering = ["provider", 'email']
    inlines = [CalendarCredentialInline]

@admin.register(Calendar)
class CalendarAdmin(admin.ModelAdmin):
    """
    Réglages locaux des calendriers. Les données du fournisseur sont en
    lecture seule, puisque la synchronisation les écraserait.
    """
    ordering = ["name"]

    list_display = [
        "id",
        "calendar_account",
        "display_name",
        "name",
        "color",
        "text_color",
        "is_active",
        "last_sync",
    ]

    list_filter = [
        "is_active",
        "last_sync",
        'calendar_account',
    ]

    search_fields = [
        "name",
        "display_name",
        "calendar_account__email",
        "calendar_account__user__email",
        "calendar_account__display_name",
    ]

    # Modifiables directement dans la liste, sans ouvrir chaque calendrier.
    list_editable = ["is_active", "color", "text_color", "display_name"]

    readonly_fields = [
        "remote_id",
        "name",
        "url",
        "components",
        "last_sync",
        "calendar_account",
    ]

    def has_add_permission(self, request):
        """Seule la synchronisation crée des calendriers."""
        return False

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Remplace les champs texte des couleurs par des sélecteurs."""
        if db_field.name == "color":
            kwargs["widget"] = ColorInput

        elif db_field.name == "text_color":
            kwargs["widget"] = OptionalColorInput

        return super().formfield_for_dbfield(
            db_field, request, **kwargs
        )