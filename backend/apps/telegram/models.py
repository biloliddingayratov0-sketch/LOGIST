from django.db import models


class TelegramLink(models.Model):
    user = models.OneToOneField("accounts.User", models.CASCADE)
    telegram_id = models.BigIntegerField(unique=True)
    last_sent_id = models.BigIntegerField(default=0)  # yuborilgan oxirgi bildirishnoma
    created_at = models.DateTimeField(auto_now_add=True)
