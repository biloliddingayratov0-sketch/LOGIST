from rest_framework.routers import SimpleRouter
from . import views

router = SimpleRouter()
router.register("routes", views.RouteViewSet)
urlpatterns = router.urls
