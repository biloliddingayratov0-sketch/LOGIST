from django.core.validators import MinValueValidator
from django.db import models
from apps.core.base import TenantModel


class Vehicle(TenantModel):
    plate_number = models.CharField(max_length=20)
    model = models.CharField(max_length=100)
    capacity_kg = models.PositiveIntegerField()
    height_cm = models.PositiveIntegerField(null=True, blank=True)
    width_cm = models.PositiveIntegerField(null=True, blank=True)
    length_cm = models.PositiveIntegerField(null=True, blank=True)
    gross_weight_kg = models.PositiveIntegerField(null=True, blank=True)
    axle_weight_kg = models.PositiveIntegerField(null=True, blank=True)
    kind = models.CharField(max_length=50, blank=True)
    condition = models.CharField(max_length=10, default="OK", choices=[("OK", "OK"), ("SERVICE", "SERVICE"), ("BROKEN", "BROKEN")])
    driver = models.ForeignKey("drivers.DriverProfile", models.PROTECT, null=True, blank=True)
    class Meta(TenantModel.Meta):
        constraints = [models.UniqueConstraint(fields=["company", "plate_number"], name="uniq_plate"),
                       models.UniqueConstraint(fields=["driver"], condition=models.Q(is_archived=False), name="one_vehicle_per_driver")]


class VehicleDocument(TenantModel):
    vehicle = models.ForeignKey("vehicles.Vehicle", models.PROTECT)
    kind = models.CharField(max_length=50)
    number = models.CharField(max_length=50)
    expires_on = models.DateField()


class ServiceRecord(TenantModel):
    vehicle = models.ForeignKey("vehicles.Vehicle", models.PROTECT)
    done_on = models.DateField()
    description = models.CharField(max_length=300)
    cost = models.DecimalField(max_digits=14, decimal_places=2, default=0, validators=[MinValueValidator(0)])
