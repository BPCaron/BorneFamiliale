from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import UserManager


class User(AbstractUser):
    """Utilisateur Django qui se connecte avec son courriel, sans nom d'utilisateur."""

    objects = UserManager()
    # Retire le champ hérité d'AbstractUser.
    username = None
    email = models.EmailField(unique=True)

    # Champ utilisé comme identifiant de connexion.
    USERNAME_FIELD = "email"
    # Champs demandés par createsuperuser, en plus du courriel et du mot de passe.
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.email
