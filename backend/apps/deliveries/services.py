from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.notifications.services import notify, notify_office, publish
from apps.orders.models import Order
from apps.orders.services import EDITABLE, set_status
from .models import Delivery, DeliveryStatusHistory

NEXT = {"ASSIGNED": {"PICKED_UP", "CANCELLED"}, "PICKED_UP": {"IN_TRANSIT", "CANCELLED"},
        "IN_TRANSIT": {"DELIVERED", "CANCELLED"}}

ORDER_STATUS = {"PICKED_UP": "PICKUP", "IN_TRANSIT": "IN_TRANSIT", "DELIVERED": "DELIVERED", "CANCELLED": "PENDING"}


def log(delivery, user):
    DeliveryStatusHistory.objects.create(delivery=delivery, company_id=delivery.company_id,
                                         status=delivery.status, changed_by=user)
    publish(delivery.company_id, {"type": "status", "delivery": delivery.pk, "status": delivery.status})


@transaction.atomic
def assign(serializer, user):
    order = Order.objects.select_for_update().get(pk=serializer.validated_data["order"].pk)
    if order.status not in EDITABLE or order.is_archived:
        raise ValidationError({"order": "Faqat yangi buyurtma biriktiriladi."})
    vehicle = serializer.validated_data["vehicle"]
    driver = serializer.validated_data["driver"]
    if driver.is_archived or not driver.is_active or not driver.user.is_active:
        raise ValidationError({"driver": "Haydovchi faol emas."})
    if vehicle.is_archived or vehicle.condition != "OK":
        raise ValidationError({"vehicle": "Transport ishga yaroqli emas."})
    if vehicle.driver_id and vehicle.driver_id != driver.pk:
        raise ValidationError({"vehicle": "Transport boshqa haydovchiga biriktirilgan."})
    if order.weight_kg > vehicle.capacity_kg:
        raise ValidationError({"vehicle": "Yuk sig'imdan katta."})
    delivery = serializer.save()
    set_status(order, "ASSIGNED", user)
    log(delivery, user)
    notify(delivery.driver.user, delivery.company_id, f"Yangi buyurtma: {order.number}")
    notify_office(delivery.company_id, f"№ {order.number}: haydovchi biriktirildi", actor=user)
    return delivery


@transaction.atomic
def change_status(delivery, status, user):
    delivery = Delivery.objects.select_for_update().get(pk=delivery.pk)
    if status not in NEXT.get(delivery.status, set()):
        raise ValidationError({"status": "Bunday o'tish mumkin emas."})
    if status == "CANCELLED" and user.role == "DRIVER":
        raise ValidationError({"status": "Haydovchi bekor qila olmaydi."})
    delivery.status = status
    delivery.save(update_fields=["status", "updated_at"])
    set_status(delivery.order, ORDER_STATUS[status], user)
    log(delivery, user)
    message = f"№ {delivery.order.number}: " + {"PICKED_UP": "yuk olindi", "IN_TRANSIT": "yo'lda",
                                               "DELIVERED": "yetkazib berish yakunlandi", "CANCELLED": "yetkazish bekor qilindi"}[status]
    notify_office(delivery.company_id, message, actor=user)
    if delivery.driver.user_id != user.pk:
        notify(delivery.driver.user, delivery.company_id, message)
    return delivery


@transaction.atomic
def reject(delivery, reason, user):
    delivery = Delivery.objects.select_for_update().get(pk=delivery.pk)
    if delivery.status != "ASSIGNED" or delivery.accepted_at:
        raise ValidationError({"status": "Faqat yangi biriktirilgan buyurtmani rad etish mumkin."})
    delivery.status = "CANCELLED"
    delivery.save(update_fields=["status", "updated_at"])
    set_status(delivery.order, ORDER_STATUS["CANCELLED"], user)
    log(delivery, user)
    notify_office(delivery.company_id, f"№ {delivery.order.number}: haydovchi rad etdi. {reason}".strip(), actor=user)
    return delivery


@transaction.atomic
def accept(delivery, user):
    delivery = Delivery.objects.select_for_update().get(pk=delivery.pk)
    if delivery.status != "ASSIGNED" or delivery.accepted_at:
        raise ValidationError({"status": "Bu buyurtmani qabul qilib bo'lmaydi."})
    delivery.accepted_at = timezone.now()
    delivery.save(update_fields=["accepted_at", "updated_at"])
    publish(delivery.company_id, {"type": "status", "delivery": delivery.pk, "status": delivery.status})
    notify_office(delivery.company_id, f"№ {delivery.order.number}: haydovchi qabul qildi", actor=user)
    return delivery
