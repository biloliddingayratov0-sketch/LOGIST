from django.db import models
from apps.core.base import TenantModel


class DriverProfile(TenantModel):
    user = models.OneToOneField("accounts.User", models.PROTECT)
    license_number = models.CharField(max_length=50)
    phone = models.CharField(max_length=30)
    is_active = models.BooleanField(default=True)
    license_expires = models.DateField(null=True, blank=True)
    class Meta(TenantModel.Meta):
        constraints = [models.UniqueConstraint(fields=["company", "license_number"], name="uniq_license")]
