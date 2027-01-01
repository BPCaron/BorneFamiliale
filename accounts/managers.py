from django.contrib.auth.models import BaseUserManager


class UserManager(BaseUserManager):
    """
    Crée les utilisateurs par courriel.

    Le gestionnaire standard de Django exige un nom d'utilisateur, que notre
    modèle n'a pas.
    """

    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Une adresse courriel est obligatoire.")

        email = self.normalize_email(email)

        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)

        user = self.model(
            email=email,
            **extra_fields,
        )

        if password == "":
            raise ValueError("Le mot de passe ne peut pas être vide.")

        # Enregistre une empreinte, jamais le mot de passe. Avec None, le compte
        # existe mais ne peut pas se connecter, par exemple pour un membre de la
        # famille qui a seulement des calendriers.
        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Un superutilisateur doit avoir is_staff=True.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Un superutilisateur doit avoir is_superuser=True.")

        return self.create_user(email, password, **extra_fields)
