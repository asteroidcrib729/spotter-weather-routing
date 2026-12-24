from django.urls import path

from .views import AnalyzeRoutesView, DemoCorridorsView, GeocodeView, HealthView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("corridors/", DemoCorridorsView.as_view(), name="corridors"),
    path("geocode/", GeocodeView.as_view(), name="geocode"),
    path("routes/analyze/", AnalyzeRoutesView.as_view(), name="routes-analyze"),
]
