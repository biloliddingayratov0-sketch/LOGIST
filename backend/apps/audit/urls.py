from rest_framework.routers import SimpleRouter
from .views import AuditViewSet, ErrorLogViewSet

router = SimpleRouter()
router.register("audit", AuditViewSet, basename="audit")
router.register("system/errors", ErrorLogViewSet, basename="errors")
urlpatterns = router.urls
