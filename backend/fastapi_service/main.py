import inspect
import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("way2agri.fastapi")

BASE_DIR = Path(__file__).resolve().parents[2]
MODELS_DIR = Path(os.environ.get("MODELS_DIR", BASE_DIR / "models"))
MODEL_PATH = MODELS_DIR / "ets_price_forecaster.joblib"
METADATA_PATH = MODELS_DIR / "model_metadata.json"

model_state = {
    "model": None,
    "metadata": {},
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    if MODEL_PATH.exists():
        model_state["model"] = joblib.load(MODEL_PATH)
        logger.info("Loaded model from %s", MODEL_PATH)
    else:
        logger.warning("Model artifact not found at %s", MODEL_PATH)

    if METADATA_PATH.exists():
        model_state["metadata"] = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
        logger.info("Loaded metadata for %s", model_state["metadata"].get("model_name"))
    yield
    model_state["model"] = None


app = FastAPI(
    title="Way2Agribusiness Price Forecasting API",
    description="Real-time monthly commodity price forecasting microservice (ETS Holt-Winters).",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PredictRequest(BaseModel):
    horizon_months: int = Field(default=12, ge=1, le=24, description="Number of future months to forecast (1-24).")
    confidence_level: float = Field(default=0.95, ge=0.50, le=0.99, description="Prediction interval confidence level.")


class ForecastPoint(BaseModel):
    date: str
    predicted_price: float
    lower_bound: float
    upper_bound: float
    mom_change_pct: float


class PredictResponse(BaseModel):
    model_name: str
    forecast_origin: str
    last_actual_price: float
    horizon_months: int
    confidence_level: float
    forecasts: List[ForecastPoint]


@app.get("/health")
def health_check():
    loaded = model_state["model"] is not None
    return {
        "status": "healthy" if loaded else "degraded",
        "model_loaded": loaded,
        "model_name": model_state["metadata"].get("model_name", "unknown"),
    }


@app.get("/model-info")
def model_info():
    if not model_state["metadata"]:
        raise HTTPException(status_code=404, detail="Model metadata not available.")
    return model_state["metadata"]


@app.post("/api/v1/predict", response_model=PredictResponse)
def predict_prices(payload: PredictRequest):
    model = model_state["model"]
    if model is None:
        raise HTTPException(status_code=503, detail="Forecasting model is not loaded.")

    try:
        alpha = round(1.0 - payload.confidence_level, 4)
        mean_fc = model.forecast(steps=payload.horizon_months)
        sim_kwargs = {"nsimulations": payload.horizon_months, "anchor": "end", "repetitions": 2000}
        if "rng" in inspect.signature(model.simulate).parameters:
            sim_kwargs["rng"] = np.random.default_rng(42)
        else:
            sim_kwargs["random_state"] = 42
        sims = model.simulate(**sim_kwargs)
        lower_q = sims.apply(lambda row: float(row.quantile(alpha / 2.0)), axis=1)
        upper_q = sims.apply(lambda row: float(row.quantile(1.0 - alpha / 2.0)), axis=1)

        last_actual = float(model_state["metadata"].get("last_actual_price", model.data.endog[-1]))
        origin = str(model_state["metadata"].get("train_end", "2025-09-01"))

        points: List[ForecastPoint] = []
        prev_price = last_actual
        for dt, pred_val, low_val, high_val in zip(mean_fc.index, mean_fc.values, lower_q.values, upper_q.values):
            pred = round(float(pred_val), 2)
            low = round(float(low_val), 2)
            high = round(float(high_val), 2)
            mom = round(((pred - prev_price) / prev_price) * 100.0, 2) if prev_price else 0.0
            points.append(
                ForecastPoint(
                    date=pd.Timestamp(dt).strftime("%Y-%m-%d"),
                    predicted_price=pred,
                    lower_bound=low,
                    upper_bound=high,
                    mom_change_pct=mom,
                )
            )
            prev_price = pred

        return PredictResponse(
            model_name=model_state["metadata"].get("model_name", "ETS Holt-Winters"),
            forecast_origin=origin,
            last_actual_price=last_actual,
            horizon_months=payload.horizon_months,
            confidence_level=payload.confidence_level,
            forecasts=points,
        )
    except Exception as exc:
        logger.exception("Prediction failed")
        raise HTTPException(status_code=500, detail=f"Prediction error: {exc}")
