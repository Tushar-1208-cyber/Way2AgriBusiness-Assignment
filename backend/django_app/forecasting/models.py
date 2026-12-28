from django.db import models


class ForecastRequestLog(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    horizon_months = models.PositiveIntegerField(default=12)
    confidence_level = models.FloatField(default=0.95)
    model_name = models.CharField(max_length=128)
    source = models.CharField(max_length=64, default="fastapi_service")
    status_code = models.PositiveIntegerField(default=200)
    response_payload = models.JSONField(default=dict)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Forecast({self.horizon_months}m, {self.model_name}, {self.source}) @ {self.created_at}"
