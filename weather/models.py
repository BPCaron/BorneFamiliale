from django.core.validators import (
    MaxValueValidator,
    MinValueValidator,
)
from django.db import models


class WeatherLocation(models.Model):
    """Lieu dont on peut afficher la météo."""

    name = models.CharField(max_length=200, verbose_name="Nom")
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6, validators=[MinValueValidator(-90), MaxValueValidator(90)]
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, validators=[MinValueValidator(-180), MaxValueValidator(180)]
    )
    is_default = models.BooleanField(default=False, verbose_name="Est valeur par défaut")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Localisations météo"
        verbose_name = "Localisation météo"
        constraints = [
            # Contrainte conditionnelle : un seul lieu par défaut à la fois.
            models.UniqueConstraint(
                fields=["is_default"],
                condition=models.Q(is_default=True),
                name="unique_default_weather_location",
            ),
        ]
