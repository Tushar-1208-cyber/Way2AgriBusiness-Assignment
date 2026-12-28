import inspect
import json
import logging
from typing import Any, Dict

import httpx
import joblib
import numpy as np
import pandas as pd
from django.conf import settings

logger = logging.getLogger("way2agri.django")

_LOCAL_MODEL = None
_LOCAL_META = None


def _get_local_model():
    global _LOCAL_MODEL, _LOCAL_META
    if _LOCAL_MODEL is None:
        model_path = settings.MODELS_DIR / "ets_price_forecaster.joblib"
        meta_path = settings.MODELS_DIR / "model_metadata.json"
        if model_path.exists():
            _LOCAL_MODEL = joblib.load(model_path)
        if meta_path.exists():
            _LOCAL_META = json.loads(meta_path.read_text(encoding="utf-8"))
    return _LOCAL_MODEL, _LOCAL_META or {}


def request_forecast(horizon_months: int = 12, confidence_level: float = 0.95) -> Dict[str, Any]:
    """
    Calls the FastAPI inference microservice over HTTP.
    Falls back to the serialized local joblib model if FastAPI is unreachable.
    """
    fastapi_url = f"{settings.FASTAPI_SERVICE_URL.rstrip('/')}/api/v1/predict"
    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.post(
                fastapi_url,
                json={"horizon_months": horizon_months, "confidence_level": confidence_level},
            )
            resp.raise_for_status()
            data = resp.json()
            data["source"] = "fastapi_service"
            return data
    except Exception as exc:
        logger.warning("FastAPI service unavailable (%s); using Django local model fallback.", exc)
        model, meta = _get_local_model()
        if model is None:
            raise RuntimeError("Neither FastAPI service nor local model artifact is available.")

        alpha = round(1.0 - confidence_level, 4)
        mean_fc = model.forecast(steps=horizon_months)
        sim_kwargs = {"nsimulations": horizon_months, "anchor": "end", "repetitions": 2000}
        if "rng" in inspect.signature(model.simulate).parameters:
            sim_kwargs["rng"] = np.random.default_rng(42)
        else:
            sim_kwargs["random_state"] = 42
        sims = model.simulate(**sim_kwargs)
        lower_q = sims.apply(lambda row: float(row.quantile(alpha / 2.0)), axis=1)
        upper_q = sims.apply(lambda row: float(row.quantile(1.0 - alpha / 2.0)), axis=1)
        last_actual = float(meta.get("last_actual_price", model.data.endog[-1]))
        origin = str(meta.get("train_end", "2025-09-01"))

        forecasts = []
        prev_price = last_actual
        for dt, pred_val, low_val, high_val in zip(mean_fc.index, mean_fc.values, lower_q.values, upper_q.values):
            pred = round(float(pred_val), 2)
            low = round(float(low_val), 2)
            high = round(float(high_val), 2)
            mom = round(((pred - prev_price) / prev_price) * 100.0, 2) if prev_price else 0.0
            forecasts.append(
                {
                    "date": pd.Timestamp(dt).strftime("%Y-%m-%d"),
                    "predicted_price": pred,
                    "lower_bound": low,
                    "upper_bound": high,
                    "mom_change_pct": mom,
                }
            )
            prev_price = pred

        return {
            "model_name": meta.get("model_name", "ETS Holt-Winters"),
            "forecast_origin": origin,
            "last_actual_price": last_actual,
            "horizon_months": horizon_months,
            "confidence_level": confidence_level,
            "forecasts": forecasts,
            "source": "django_local_fallback",
        }
