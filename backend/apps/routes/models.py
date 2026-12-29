from django.db import models
from apps.core.base import TenantModel


class Route(TenantModel):
    delivery = models.OneToOneField("deliveries.Delivery", models.PROTECT)
    distance_km = models.DecimalField(max_digits=8, decimal_places=2)
    checkpoints = models.JSONField(default=list, blank=True)
