from apps.core.base import OFFICE, TenantViewSet
from .models import Payment, Expense
from .serializers import PaymentSerializer, ExpenseSerializer


class PaymentViewSet(TenantViewSet):
    queryset = Payment.objects.select_related("order")
    serializer_class = PaymentSerializer
    read_roles = write_roles = ("DIRECTOR",)


class ExpenseViewSet(TenantViewSet):
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer
    search_fields = ["category"]
    read_roles = write_roles = ("DIRECTOR",)
