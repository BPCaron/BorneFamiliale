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
    model = CalendarCredential
    form = CalendarCredentialForm
    fields = ["name", "new_value"]
    extra = 0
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
        return False

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "color":
            kwargs["widget"] = ColorInput

        elif db_field.name == "text_color":
            kwargs["widget"] = OptionalColorInput

        return super().formfield_for_dbfield(
            db_field, request, **kwargs
        )