from django.contrib import admin
from .models import Calendar
from .widgets import ColorInput, OptionalColorInput


@admin.register(Calendar)
class CalendarAdmin(admin.ModelAdmin):
    ordering = ["name"]

    list_display = [
        "id",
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
    ]

    search_fields = ["name", "display_name"]

    list_editable = ["is_active", "color", "text_color", "display_name"]

    readonly_fields = [
        "remote_id",
        "name",
        "url",
        "components",
        "last_sync",
    ]

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "color":
            kwargs["widget"] = ColorInput

        elif db_field.name == "text_color":
            kwargs["widget"] = OptionalColorInput

        return super().formfield_for_dbfield(
            db_field, request, **kwargs
        )