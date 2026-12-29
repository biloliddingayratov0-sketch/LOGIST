from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.core.base import TenantModel


class GPSLocation(TenantModel):
    delivery = models.ForeignKey("deliveries.Delivery", models.PROTECT)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(max_digits=9, decimal_places=6, validators=[MinValueValidator(-180), MaxValueValidator(180)])
    recorded_at = models.DateTimeField()
    class Meta(TenantModel.Meta):
        indexes = [models.Index(fields=["delivery", "recorded_at"])]
