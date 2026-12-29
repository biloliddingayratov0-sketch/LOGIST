from rest_framework.routers import SimpleRouter
from . import views

router = SimpleRouter()
router.register("drivers", views.DriverProfileViewSet)
urlpatterns = router.urls
