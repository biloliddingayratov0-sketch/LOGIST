from rest_framework.routers import SimpleRouter
from .views import PlaceViewSet

router = SimpleRouter()
router.register("places", PlaceViewSet)
urlpatterns = router.urls
