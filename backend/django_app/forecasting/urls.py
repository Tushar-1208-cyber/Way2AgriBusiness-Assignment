from django.urls import path
from . import views

urlpatterns = [
    path("health/", views.health_view, name="api-health"),
    path("forecasts/predict/", views.predict_view, name="api-predict"),
    path("forecasts/historical-data/", views.historical_data_view, name="api-historical-data"),
    path("forecasts/logs/", views.request_logs_view, name="api-logs"),
]
