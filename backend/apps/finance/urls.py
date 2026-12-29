from rest_framework.routers import SimpleRouter
from . import views

router = SimpleRouter()
router.register("payments", views.PaymentViewSet)
router.register("expenses", views.ExpenseViewSet)
urlpatterns = router.urls
