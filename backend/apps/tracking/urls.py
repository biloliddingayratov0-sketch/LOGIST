from rest_framework.routers import SimpleRouter
from . import views

router = SimpleRouter()
router.register("tracking", views.GPSLocationViewSet)
urlpatterns = router.urls
