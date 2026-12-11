from django.db import models

from django.core.validators import RegexValidator


class Airport(models.Model):
    name = models.CharField(max_length=55, unique=True)
    city = models.CharField(max_length=55)
    country = models.CharField(max_length=55)
    iata_code = models.CharField(
        max_length=3,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"\A[A-Z]{3}\Z",
                message="IATA code must contain exactly 3 uppercase Latin letters.",
            ),
        ],
    )

    def __str__(self):
        return f"{self.name} ({self.iata_code})"


class AirplaneType(models.Model):
    name = models.CharField(max_length=55, unique=True)

    def __str__(self):
        return self.name


