from django.contrib import admin
from django import forms
from .models import Calendar
from .widgets import ColorInput, OptionalColorInput

class ColorInput(forms.TextInput):
    input_type = "color"


@admin.register(Calendar)
class CalendarAdmin(admin.ModelAdmin):
    ordering = ["name"]

    list_display = [
        "id",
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

    search_fields = ["name"]

    list_editable = ["is_active", "color", "text_color"]

    readonly_fields = [
        "remote_id",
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