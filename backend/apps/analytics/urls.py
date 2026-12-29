from django.urls import path
from .reports import export, report
from .views import summary

urlpatterns = [path("analytics/summary/", summary), path("analytics/report/", report), path("analytics/export/", export)]
