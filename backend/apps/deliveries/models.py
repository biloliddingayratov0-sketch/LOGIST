from django.db import models
from apps.core.base import TenantModel


class Delivery(TenantModel):
    class Status(models.TextChoices):
        ASSIGNED = "ASSIGNED"
        PICKED_UP = "PICKED_UP"
        IN_TRANSIT = "IN_TRANSIT"
        DELIVERED = "DELIVERED"
        CANCELLED = "CANCELLED"
    order = models.ForeignKey("orders.Order", models.PROTECT)
    driver = models.ForeignKey("drivers.DriverProfile", models.PROTECT)
    vehicle = models.ForeignKey("vehicles.Vehicle", models.PROTECT)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.values[0])
    accepted_at = models.DateTimeField(null=True, blank=True)
    class Meta(TenantModel.Meta):
        constraints = [
            models.UniqueConstraint(fields=["order"], condition=models.Q(status__in=["ASSIGNED", "PICKED_UP", "IN_TRANSIT"]), name="one_active_order"),
            models.UniqueConstraint(fields=["driver"], condition=models.Q(status__in=["ASSIGNED", "PICKED_UP", "IN_TRANSIT"]), name="one_active_driver"),
            models.UniqueConstraint(fields=["vehicle"], condition=models.Q(status__in=["ASSIGNED", "PICKED_UP", "IN_TRANSIT"]), name="one_active_vehicle"),
        ]


class DeliveryStatusHistory(TenantModel):
    delivery = models.ForeignKey("deliveries.Delivery", models.PROTECT, related_name="history")
    status = models.CharField(max_length=20)
    changed_by = models.ForeignKey("accounts.User", models.PROTECT)
