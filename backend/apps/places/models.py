from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.core.base import TenantModel


class Place(TenantModel):
    kind = models.CharField(max_length=10, choices=[("PARKING", "PARKING"), ("REST", "REST"), ("FUEL", "FUEL"), ("RADAR", "RADAR")])
    name = models.CharField(max_length=200)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(max_digits=9, decimal_places=6, validators=[MinValueValidator(-180), MaxValueValidator(180)])
    note = models.CharField(max_length=300, blank=True)
