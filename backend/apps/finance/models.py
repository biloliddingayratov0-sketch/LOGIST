from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models
from apps.core.base import TenantModel


class Payment(TenantModel):
    order = models.ForeignKey("orders.Order", models.PROTECT)
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    paid_on = models.DateField()
    status = models.CharField(max_length=10, default="PAID", choices=[(s, s) for s in ("PENDING", "PAID", "CANCELLED")])


class Expense(TenantModel):
    category = models.CharField(max_length=50)
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    spent_on = models.DateField()
    status = models.CharField(max_length=10, default="PAID", choices=[(s, s) for s in ("PENDING", "PAID", "CANCELLED")])
    driver = models.ForeignKey("drivers.DriverProfile", models.PROTECT, null=True, blank=True)
    vehicle = models.ForeignKey("vehicles.Vehicle", models.PROTECT, null=True, blank=True)
