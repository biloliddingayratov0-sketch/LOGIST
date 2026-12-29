import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction

from apps.accounts.models import User

from .models import Notification

logger = logging.getLogger(__name__)


def push(user_id, message):
    try:
        async_to_sync(get_channel_layer().group_send)(f"user_{user_id}", {"type": "notify", "message": message})
    except Exception:
        logger.exception("Bildirishnoma yuborilmadi (user=%s)", user_id)


def publish(company_id, payload):
    """Voqeani faqat shu kompaniya xodimlari va super adminga, tranzaksiyadan keyin yuboradi."""
    def send():
        for group in (f"company_{company_id}", "company_all"):
            try:
                async_to_sync(get_channel_layer().group_send)(group, {"type": "event", "payload": payload})
            except Exception:
                logger.exception("Realtime voqea yuborilmadi (%s)", group)

    transaction.on_commit(send)


def notify(user, company_id, message):
    Notification.objects.create(user=user, company_id=company_id, message=message)
    transaction.on_commit(lambda: push(user.pk, message))
    if settings.EMAIL_NOTIFICATIONS:
        transaction.on_commit(lambda: send_mail("LOGIX", message, None, [user.email], fail_silently=True))


def notify_office(company_id, message, actor=None):
    users = User.objects.filter(company_id=company_id, is_active=True, role__in=("DIRECTOR", "DISPATCHER"))
    for user in users.exclude(pk=getattr(actor, "pk", None)):
        notify(user, company_id, message)
