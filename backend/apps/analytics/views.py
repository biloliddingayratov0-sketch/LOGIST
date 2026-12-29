from django.db.models import Count, Q, Sum
from django.utils.dateparse import parse_date
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from apps.deliveries.models import Delivery
from apps.drivers.models import DriverProfile
from apps.finance.models import Expense, Payment
from apps.orders.models import Order
from apps.vehicles.models import Vehicle

ACTIVE = ["ASSIGNED", "PICKED_UP", "IN_TRANSIT"]


class Office(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if getattr(user, "role", None) == "SUPER_ADMIN":
            return True
        return getattr(user, "role", None) in ("DIRECTOR", "DISPATCHER") and bool(user.company and user.company.is_active)


def period(request):
    result = {}
    for key, lookup in (("from", "gte"), ("to", "lte")):
        raw = request.query_params.get(key)
        if raw:
            try:
                value = parse_date(raw)
            except ValueError:
                value = None
            if not value:
                raise ValidationError({key: "Sana YYYY-MM-DD bo'lsin."})
            result[lookup] = value
    return result


@api_view(["GET"])
@permission_classes([Office])
def summary(request):
    user = request.user
    scope = {"is_archived": False}
    if user.role != "SUPER_ADMIN":
        scope["company_id"] = user.company_id
    dates = period(request)
    between = lambda field: {f"{field}__{lookup}": value for lookup, value in dates.items()}

    orders = Order.objects.filter(**scope, **between("created_at__date"))
    deliveries = Delivery.objects.filter(**scope)
    vehicles = Vehicle.objects.filter(**scope)
    delivered = deliveries.filter(status="DELIVERED", **between("updated_at__date"))
    data = {
        "orders": list(orders.values("status").annotate(count=Count("id")).order_by("status")),
        "drivers": DriverProfile.objects.filter(**scope).count(),
        "vehicles": vehicles.count(),
        "busy_vehicles": deliveries.filter(status__in=ACTIVE).values("vehicle").distinct().count(),
        "active_deliveries": deliveries.filter(status__in=ACTIVE).count(),
        "performance": list(delivered.values("driver__license_number", "driver__user__email")
                            .annotate(delivered=Count("id")).order_by("-delivered")[:10]),
    }
    if user.role != "DISPATCHER":
        total = lambda qs, field: qs.filter(**scope, **between(field)).aggregate(v=Sum("amount"))["v"] or 0
        data["income"] = total(Payment.objects.filter(status="PAID"), "paid_on")
        data["expenses"] = total(Expense.objects.filter(status="PAID"), "spent_on")
    return Response(data)
