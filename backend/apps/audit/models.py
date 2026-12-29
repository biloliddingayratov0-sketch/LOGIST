from django.db import models


class AuditLog(models.Model):
    company = models.ForeignKey("companies.Company", models.PROTECT, null=True)
    user = models.ForeignKey("accounts.User", models.PROTECT)
    action = models.CharField(max_length=20)
    entity = models.CharField(max_length=50)
    entity_id = models.BigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]


class ErrorLog(models.Model):
    """Kutilmagan server xatolari. Xabar matni saqlanmaydi (maxfiy ma'lumot tushishi mumkin)."""

    method = models.CharField(max_length=10)
    path = models.CharField(max_length=300)
    error = models.CharField(max_length=200)
    user_id_ref = models.BigIntegerField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
