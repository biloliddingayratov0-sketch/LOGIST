import csv
import io
import os

from django.db.models import Count, DateField, Q, Sum
from django.db.models.functions import Trunc
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from xml.sax.saxutils import escape

from apps.deliveries.models import Delivery
from apps.finance.models import Expense, Payment
from apps.orders.models import Order
from .views import Office, period

MAX_ROWS = 5000


def number(request, name):
    value = request.query_params.get(name, "")
    if value and not value.isdigit():
        raise ValidationError({name: "Butun son bo'lsin."})
    return int(value) if value else None


def filtered(request, model, date_field, driver_path=None):
    user = request.user
    qs = model.objects.filter(is_archived=False)
    company = number(request, "company") if user.role == "SUPER_ADMIN" else user.company_id
    if company:
        qs = qs.filter(company_id=company)
    qs = qs.filter(**{f"{date_field}__{k}": v for k, v in period(request).items()})
    driver = number(request, "driver")
    if driver and driver_path:
        qs = qs.filter(**{driver_path: driver})
    return qs


def orders_of(request):
    qs = filtered(request, Order, "created_at__date", "delivery__driver_id").distinct()
    status = request.query_params.get("status")
    return qs.filter(status=status) if status else qs


@api_view(["GET"])
@permission_classes([Office])
def report(request):
    group = request.query_params.get("group", "day")
    if group not in ("day", "week", "month"):
        raise ValidationError({"group": "day, week yoki month."})
    rows = {}

    def collect(qs, field, key, value):
        data = qs.annotate(p=Trunc(field, group, output_field=DateField())).values("p").annotate(v=value).order_by()
        for item in data:
            rows.setdefault(str(item["p"]), {})[key] = item["v"]

    orders = orders_of(request)
    deliveries = filtered(request, Delivery, "created_at__date", "driver_id")
    collect(Order.objects.filter(pk__in=orders.values("pk")), "created_at", "orders", Count("id"))
    collect(deliveries, "created_at", "deliveries", Count("id"))
    money = request.user.role != "DISPATCHER"
    # Moliya haydovchi bo'yicha: daromad shu haydovchi yetkazgan buyurtmalardan, xarajat unga bog'langanlaridan.
    if money:
        paid = Payment.objects.filter(pk__in=filtered(request, Payment, "paid_on", "order__delivery__driver_id").values("pk"))
        collect(paid.filter(status="PAID"), "paid_on", "income", Sum("amount"))
        collect(filtered(request, Expense, "spent_on", "driver_id").filter(status="PAID"), "spent_on", "expenses", Sum("amount"))
    keys = ["orders", "deliveries"] + (["income", "expenses"] if money else [])
    vehicles = deliveries.values("vehicle__plate_number").annotate(
        total=Count("id"), delivered=Count("id", filter=Q(status="DELIVERED"))).order_by("-total")[:20]
    drivers = deliveries.values("driver__license_number").annotate(
        total=Count("id"), delivered=Count("id", filter=Q(status="DELIVERED"))).order_by("-delivered")[:20]
    return Response({
        "series": [{"period": p, **{k: rows[p].get(k, 0) for k in keys}} for p in sorted(rows)],
        "vehicles": list(vehicles), "drivers": list(drivers),
    })


EXPORTS = {
    "orders": (["number", "customer_name", "status", "price", "created_at"], orders_of),
    "payments": (["order__number", "amount", "status", "paid_on"], lambda r: filtered(r, Payment, "paid_on")),
    "expenses": (["category", "amount", "status", "spent_on"], lambda r: filtered(r, Expense, "spent_on")),
}


def safe(value):
    text = str(value if value is not None else "")
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text  # CSV formula injection


def font():
    for path in (os.environ.get("PDF_FONT"), "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if path and os.path.exists(path):
            pdfmetrics.registerFont(TTFont("report", path))
            return "report"
    return "Helvetica"


@api_view(["GET"])
@permission_classes([Office])
def export(request):
    if request.user.role == "DISPATCHER":
        return Response(status=403)
    kind, fmt = request.query_params.get("type"), request.query_params.get("as", "csv")
    if kind not in EXPORTS or fmt not in ("csv", "pdf"):
        raise ValidationError({"type": "orders, payments, expenses; as=csv|pdf."})
    columns, source = EXPORTS[kind]
    rows = list(source(request).order_by("id").values_list(*columns)[: MAX_ROWS + 1])
    if len(rows) > MAX_ROWS:
        raise ValidationError({"from": f"{MAX_ROWS} qatordan ko'p. Davrni qisqartiring."})
    if fmt == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(columns)
        writer.writerows([safe(v) for v in row] for row in rows)
        content, mime = buffer.getvalue().encode("utf-8-sig"), "text/csv"
    else:
        buffer = io.BytesIO()
        name = font()
        style = getSampleStyleSheet()["BodyText"]
        style.fontName = name
        cells = [[Paragraph(escape(str(v if v is not None else "")), style) for v in row] for row in [columns, *rows]]
        SimpleDocTemplate(buffer, pagesize=landscape(A4)).build([Table(cells, repeatRows=1)])
        content, mime = buffer.getvalue(), "application/pdf"
    response = HttpResponse(content, content_type=mime)
    response["Content-Disposition"] = f'attachment; filename="logix-{kind}.{fmt}"'
    return response
