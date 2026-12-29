from django.db import models
from apps.core.base import TenantModel


class Notification(TenantModel):
    user = models.ForeignKey("accounts.User", models.PROTECT)
    message = models.CharField(max_length=300)
    is_read = models.BooleanField(default=False)
