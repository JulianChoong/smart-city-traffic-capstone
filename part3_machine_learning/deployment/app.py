"""Traffic prediction API (Task 6.3): a simple FastAPI mock-up serving the champion models.

Run from this folder:   python -m uvicorn app:app
Then open http://127.0.0.1:8000/docs in a browser to try it.
"""
import json
import logging
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

P3 = Path(__file__).resolve().parents[1]
(P3 / "logs").mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.FileHandler(P3 / "logs" / "api.log", encoding="utf-8"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)

# Load the champion models saved by the Task 1 notebook
regressor = joblib.load(P3 / "models" / "volume_regressor.joblib")
classifier = joblib.load(P3 / "models" / "risk_classifier.joblib")
with open(P3 / "models" / "model_info.json") as f:
    model_info = json.load(f)
FEATURES = model_info["features"]
WEATHER_TYPES = model_info["weather_types"]
Q1, Q2, Q3 = model_info["quartiles"]
logger.info("Models loaded: %d features, %d weather types", len(FEATURES), len(WEATHER_TYPES))

app = FastAPI(title="Smart City Traffic API", description="Predicts traffic volume and proxy risk for one hour on I-94.")


class TrafficInput(BaseModel):
    date_time: datetime = Field(examples=["2018-05-02 08:00"])
    temp_c: float = Field(15.0, ge=-40, le=45)
    clouds_all: int = Field(40, ge=0, le=100)
    rain_1h: float = Field(0.0, ge=0)
    snow_1h: float = Field(0.0, ge=0)
    weather_main: str = Field("Clouds", examples=["Clear"])
    is_holiday: int = Field(0, ge=0, le=1)


def build_features(item: TrafficInput) -> pd.DataFrame:
    """Turn one request into the same 24 features the models were trained on."""
    t = item.date_time
    row = {
        "hour": t.hour, "day_of_week": t.weekday(), "month": t.month, "is_weekend": int(t.weekday() >= 5),
        "hour_sin": np.sin(2 * np.pi * t.hour / 24), "hour_cos": np.cos(2 * np.pi * t.hour / 24),
        "day_of_week_sin": np.sin(2 * np.pi * t.weekday() / 7), "day_of_week_cos": np.cos(2 * np.pi * t.weekday() / 7),
        "is_holiday": item.is_holiday, "temp_c": item.temp_c, "clouds_all": item.clouds_all,
        "rain_1h": item.rain_1h, "snow_1h": item.snow_1h,
    }
    for w in WEATHER_TYPES:
        row["wx_" + w] = int(item.weather_main == w)
    return pd.DataFrame([row])[FEATURES].astype(float)


def category(volume: float) -> str:
    if volume <= Q1:
        return "Low"
    elif volume <= Q2:
        return "Medium"
    elif volume <= Q3:
        return "High"
    return "Severe"


@app.get("/")
def health():
    return {"status": "ok", "models": ["traffic-volume-regressor@champion", "traffic-risk-classifier@champion"]}


@app.post("/predict")
def predict(item: TrafficInput):
    item.weather_main = item.weather_main.strip().title()
    if item.weather_main not in WEATHER_TYPES:
        logger.error("Invalid weather_main '%s'", item.weather_main)
        raise HTTPException(status_code=422, detail=f"weather_main must be one of {WEATHER_TYPES}")
    X = build_features(item)
    volume = float(regressor.predict(X)[0])
    risk = float(classifier.predict_proba(X)[0, 1])
    result = {
        "date_time": item.date_time.strftime("%Y-%m-%d %H:%M"),
        "predicted_traffic_volume": round(volume),
        "congestion_category": category(volume),
        "high_risk_probability": round(risk, 3),
        "high_risk": risk >= 0.5,
    }
    logger.info("Prediction for %s, %s: %s vehicles (%s), risk %.3f",
                result["date_time"], item.weather_main, result["predicted_traffic_volume"],
                result["congestion_category"], risk)
    return result
