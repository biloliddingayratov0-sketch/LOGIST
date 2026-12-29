from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.core.base import TenantModel


class Order(TenantModel):
    class Status(models.TextChoices):
        NEW = "NEW"
        PENDING = "PENDING"
        ASSIGNED = "ASSIGNED"
        PICKUP = "PICKUP"
        IN_TRANSIT = "IN_TRANSIT"
        DELIVERED = "DELIVERED"
        CANCELLED = "CANCELLED"
    number = models.CharField(max_length=30)
    customer_name = models.CharField(max_length=200)
    pickup_address = models.CharField(max_length=300)
    destination_address = models.CharField(max_length=300)
    weight_kg = models.PositiveIntegerField()
    cargo_description = models.CharField(max_length=300, blank=True)
    price = models.DecimalField(max_digits=14, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    deadline = models.DateTimeField(null=True, blank=True)
    customer = models.ForeignKey("accounts.User", models.PROTECT, null=True, blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    pickup_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True,
                                         validators=[MinValueValidator(-90), MaxValueValidator(90)])
    pickup_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True,
                                         validators=[MinValueValidator(-180), MaxValueValidator(180)])
    destination_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True,
                                              validators=[MinValueValidator(-90), MaxValueValidator(90)])
    destination_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True,
                                              validators=[MinValueValidator(-180), MaxValueValidator(180)])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.values[0])
    class Meta(TenantModel.Meta):
        constraints = [models.UniqueConstraint(fields=["company", "number"], name="uniq_order_number")]
        indexes = [models.Index(fields=["company", "status"])]


class OrderStatusHistory(TenantModel):
    order = models.ForeignKey("orders.Order", models.PROTECT, related_name="history")
    status = models.CharField(max_length=20)
    changed_by = models.ForeignKey("accounts.User", models.PROTECT)
