from django.urls import path
from rest_framework.routers import SimpleRouter
from . import codes, social, views

router = SimpleRouter()
router.register("users", views.UserViewSet, basename="user")
urlpatterns = router.urls + [
    path("auth/login/", views.login),
    path("auth/code/login/", codes.login_code),
    path("auth/code/register/", codes.register),
    path("auth/code/verify/", codes.verify),
    path("auth/social/", social.social),
    path("auth/refresh/", views.refresh),
    path("auth/logout/", views.logout),
    path("auth/logout-all/", views.logout_all),
    path("auth/me/", views.me),
    path("auth/email/verify/", views.verify_request),
    path("auth/email/verify/confirm/", views.verify_confirm),
    path("auth/sessions/", views.sessions),
    path("auth/sessions/<int:pk>/", views.session_delete),
    path("auth/password/change/", views.change_password),
    path("auth/password/reset/", views.reset_request),
    path("auth/password/reset/confirm/", views.reset_confirm),
]
