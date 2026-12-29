from rest_framework.routers import SimpleRouter
from . import views

router = SimpleRouter()
router.register("vehicles", views.VehicleViewSet)
router.register("vehicle-documents", views.VehicleDocumentViewSet)
router.register("service-records", views.ServiceRecordViewSet)
urlpatterns = router.urls
