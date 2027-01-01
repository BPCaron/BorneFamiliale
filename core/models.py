import uuid

from django.db import models


class BaseModel(models.Model):
    id = models.BigAutoField(primary_key=True)

    public_id = models.UUIDField(
        verbose_name="Identifiant public",
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Dernière modification",
    )

    class Meta:
        abstract = True
