import json
import httpx
import pandas as pd
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods

from .models import ForecastRequestLog
from .services import request_forecast


@require_GET
def health_view(request):
    fastapi_status = "unreachable"
    try:
        with httpx.Client(timeout=2.0) as client:
            r = client.get(f"{settings.FASTAPI_SERVICE_URL.rstrip('/')}/health")
            if r.status_code == 200:
                fastapi_status = r.json().get("status", "healthy")
    except Exception:
        pass

    return JsonResponse({
        "django_status": "healthy",
        "fastapi_status": fastapi_status,
        "fastapi_url": settings.FASTAPI_SERVICE_URL,
    })


@csrf_exempt
@require_http_methods(["POST", "GET"])
def predict_view(request):
    if request.method == "GET":
        horizon_months = int(request.GET.get("horizon_months", 12))
        confidence_level = float(request.GET.get("confidence_level", 0.95))
    else:
        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON body."}, status=400)
        horizon_months = body.get("horizon_months", 12)
        confidence_level = body.get("confidence_level", 0.95)

    if not isinstance(horizon_months, int) or not (1 <= horizon_months <= 24):
        return JsonResponse({"error": "horizon_months must be an integer between 1 and 24."}, status=400)
    if not isinstance(confidence_level, (int, float)) or not (0.50 <= float(confidence_level) <= 0.99):
        return JsonResponse({"error": "confidence_level must be between 0.50 and 0.99."}, status=400)

    try:
        result = request_forecast(horizon_months=horizon_months, confidence_level=float(confidence_level))
        ForecastRequestLog.objects.create(
            horizon_months=horizon_months,
            confidence_level=float(confidence_level),
            model_name=result.get("model_name", "unknown"),
            source=result.get("source", "unknown"),
            status_code=200,
            response_payload=result,
        )
        return JsonResponse(result, status=200)
    except Exception as exc:
        return JsonResponse({"error": str(exc)}, status=503)


@require_GET
def historical_data_view(request):
    limit = int(request.GET.get("limit", 60))
    df = pd.read_csv(settings.INPUT_CSV_PATH)
    df = df.sort_values("date").tail(limit)
    records = df.to_dict(orient="records")
    return JsonResponse({"count": len(records), "data": records})


@require_GET
def request_logs_view(request):
    logs = list(
        ForecastRequestLog.objects.values(
            "id", "created_at", "horizon_months", "confidence_level", "model_name", "source", "status_code"
        )[:20]
    )
    return JsonResponse({"count": len(logs), "logs": logs})
