from django.urls import include, path
from apps.core.views import health
from apps.core.youtube import search as youtube_search

urlpatterns = [
    path("api/v1/health/", health),
    path("api/v1/youtube/search/", youtube_search),
    path("api/v1/", include("apps.telegram.urls")),
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.companies.urls")),
    path("api/v1/", include("apps.drivers.urls")),
    path("api/v1/", include("apps.vehicles.urls")),
    path("api/v1/", include("apps.orders.urls")),
    path("api/v1/", include("apps.deliveries.urls")),
    path("api/v1/", include("apps.routes.urls")),
    path("api/v1/", include("apps.tracking.urls")),
    path("api/v1/", include("apps.finance.urls")),
    path("api/v1/", include("apps.notifications.urls")),
    path("api/v1/", include("apps.audit.urls")),
    path("api/v1/", include("apps.analytics.urls")),
    path("api/v1/", include("apps.places.urls")),
]
