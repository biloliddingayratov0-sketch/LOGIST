from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.notifications.services import notify
from .models import Order, OrderStatusHistory

LABELS = {"NEW": "qabul qilindi", "PENDING": "kutilmoqda", "ASSIGNED": "haydovchi biriktirildi", "PICKUP": "yuk olinmoqda",
          "IN_TRANSIT": "yo'lda", "DELIVERED": "yetkazildi", "CANCELLED": "bekor qilindi"}
EDITABLE = ("NEW", "PENDING")
# Qo'lda o'tishlar. Qolganlari yetkazib berish holatidan avtomatik kelib chiqadi.
MANUAL = {"NEW": {"PENDING", "CANCELLED"}, "PENDING": {"CANCELLED"}}


def set_status(order, status, user):
    order.status = status
    order.save(update_fields=["status", "updated_at"])
    OrderStatusHistory.objects.create(order=order, company_id=order.company_id, status=status, changed_by=user)
    if order.customer_id and order.customer_id != user.pk:
        notify(order.customer, order.company_id, f"№ {order.number}: {LABELS[status]}")


@transaction.atomic
def change_manually(order, status, user):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if status not in MANUAL.get(order.status, set()):
        raise ValidationError({"status": "Bunday o'tish mumkin emas. Faol yetkazishni avval bekor qiling."})
    set_status(order, status, user)
    return order
