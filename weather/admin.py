from django.contrib import admin

from .models import WeatherLocation


@admin.register(WeatherLocation)
class WeatherLocationAdmin(admin.ModelAdmin):
    ordering = ["name"]

    list_display = [
        "id",
        "name",
        "latitude",
        "longitude",
        "is_default",
    ]

    list_filter = [
        "is_default",
    ]

    search_fields = ["name"]

    list_editable = ["name", "latitude", "longitude", "is_default"]
