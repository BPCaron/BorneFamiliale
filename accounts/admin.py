from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Admin des utilisateurs, adapté à l'absence de nom d'utilisateur."""

    model = User

    ordering = ["email"]

    list_display = [
        "email",
        "first_name",
        "last_name",
        "is_staff",
        "is_active",
    ]

    search_fields = [
        "email",
        "first_name",
        "last_name",
    ]

    fieldsets = (
        (
            None,
            {
                "fields": ("email", "password"),
            },
        ),
        (
            "Informations personnelles",
            {
                "fields": ("first_name", "last_name"),
            },
        ),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (
            "Dates importantes",
            {
                "fields": ("last_login", "date_joined"),
            },
        ),
    )

    # Formulaire de création seulement. fieldsets sert à la modification.
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
