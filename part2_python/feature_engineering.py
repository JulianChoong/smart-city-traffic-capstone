"""Part 2 – Task 2: feature engineering with NumPy and pandas.

Input: the cleaned, one-row-per-hour data from pipeline.py. Output: ML-ready features.

Feature groups (documented in README.md):
- Time: hour, day_of_week (0 = Monday), month, year, is_weekend, is_holiday, is_rush_hour,
  cyclical sin/cos encodings of hour, day of week and month (so 23:00 sits next to 00:00).
- Weather: temp_c, one-hot weather_main (wx_*), weather_severity (ordinal 0-5),
  is_precipitation, is_low_visibility, is_severe_weather, is_heavy_cloud.
- Scaled numerics: temp_z (z-score), clouds_scaled (min-max 0-1), rain_log_scaled (log1p then min-max).
  Scaling here uses full-data statistics for analysis/visualisation. Part 3 re-fits scalers on the
  training split only, which avoids test-set leakage.
- Target: congestion_category from the QUARTILES of traffic_volume (Low <= Q1 < Medium <= Q2 <
  High <= Q3 < Severe), congestion_level 0-3, plus is_congested (> 5,500, the Part 1 definition).
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

WEATHER_CATEGORIES = ["Clear", "Clouds", "Drizzle", "Fog", "Haze", "Mist", "Rain", "Smoke",
                      "Snow", "Squall", "Thunderstorm"]
WEATHER_SEVERITY = {"Clear": 0, "Clouds": 1, "Haze": 2, "Mist": 2, "Drizzle": 2, "Smoke": 2,
                    "Fog": 3, "Rain": 3, "Snow": 4, "Thunderstorm": 4, "Squall": 5}
SEVERE_WEATHER = ["Thunderstorm", "Snow", "Squall"]          # reused for the Part 3 proxy label
LOW_VISIBILITY = ["Mist", "Fog", "Haze", "Smoke"]
PRECIPITATION = ["Drizzle", "Rain", "Snow", "Thunderstorm", "Squall"]
SEVERE_DESCRIPTION_WORDS = ("heavy", "freezing", "sleet", "squall")
CONGESTION_LABELS = ["Low", "Medium", "High", "Severe"]
CONGESTION_THRESHOLD_PART1 = 5500


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    dt = df["date_time"]
    df["hour"] = dt.dt.hour
    df["day_of_week"] = dt.dt.day_of_week
    df["day_name"] = dt.dt.day_name()
    df["month"] = dt.dt.month
    df["year"] = dt.dt.year
    df["date"] = dt.dt.date.astype(str)
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
    df["is_holiday"] = (df["holiday"] != "None").astype(int)
    df["is_rush_hour"] = ((df["is_weekend"] == 0) & (df["is_holiday"] == 0)
                          & df["hour"].isin([6, 7, 8, 15, 16, 17])).astype(int)
    # cyclical encodings: map a period onto the unit circle
    for col, period in (("hour", 24), ("day_of_week", 7), ("month", 12)):
        angle = 2 * np.pi * df[col].to_numpy() / period
        df[f"{col}_sin"] = np.round(np.sin(angle), 6)
        df[f"{col}_cos"] = np.round(np.cos(angle), 6)
    logger.info("Time features added: hour, day_of_week, month, year, is_weekend, is_holiday, is_rush_hour + 6 cyclical")
    logger.debug("Weekend share %.4f, holiday share %.4f, rush-hour share %.4f",
                 df["is_weekend"].mean(), df["is_holiday"].mean(), df["is_rush_hour"].mean())
    return df


def add_weather_features(df: pd.DataFrame) -> pd.DataFrame:
    df["temp_c"] = np.round(df["temp"].to_numpy() - 273.15, 2)
    wx = pd.Categorical(df["weather_main"], categories=WEATHER_CATEGORIES)
    dummies = pd.get_dummies(wx, prefix="wx", dtype=int)
    dummies.index = df.index
    df = pd.concat([df, dummies], axis=1)
    df["weather_severity"] = df["weather_main"].map(WEATHER_SEVERITY).fillna(2).astype(int)
    desc = df["weather_description"].str.lower()
    df["is_precipitation"] = (df["weather_main"].isin(PRECIPITATION) | (df["rain_1h"] > 0)
                              | (df["snow_1h"] > 0)).astype(int)
    df["is_low_visibility"] = df["weather_main"].isin(LOW_VISIBILITY).astype(int)
    df["is_severe_weather"] = (df["weather_main"].isin(SEVERE_WEATHER)
                               | desc.str.contains("|".join(SEVERE_DESCRIPTION_WORDS), regex=True)).astype(int)
    df["is_heavy_cloud"] = (df["clouds_all"] >= 90).astype(int)
    logger.info("Weather features added: temp_c, %d one-hot wx_* columns, weather_severity, is_precipitation, "
                "is_low_visibility, is_severe_weather, is_heavy_cloud", dummies.shape[1])
    logger.debug("Indicator shares: precipitation %.4f, low visibility %.4f, severe %.4f, heavy cloud %.4f",
                 df["is_precipitation"].mean(), df["is_low_visibility"].mean(),
                 df["is_severe_weather"].mean(), df["is_heavy_cloud"].mean())
    return df


def add_scaled_features(df: pd.DataFrame) -> pd.DataFrame:
    t = df["temp_c"].to_numpy(dtype=float)
    mu, sd = t.mean(), t.std(ddof=0)
    df["temp_z"] = np.round((t - mu) / sd, 6)
    c = df["clouds_all"].to_numpy(dtype=float)
    cmin, cmax = c.min(), c.max()
    df["clouds_scaled"] = np.round((c - cmin) / (cmax - cmin), 6) if cmax > cmin else 0.0
    r = np.log1p(df["rain_1h"].to_numpy(dtype=float))
    rmax = r.max()
    df["rain_log_scaled"] = np.round(r / rmax, 6) if rmax > 0 else 0.0
    logger.info("Scaled features added: temp_z (z-score), clouds_scaled (min-max), rain_log_scaled (log1p + min-max)")
    logger.debug("Scaling parameters: temp_c mean=%.4f sd=%.4f; clouds min=%.0f max=%.0f; log1p(rain) max=%.4f",
                 mu, sd, cmin, cmax, rmax)
    return df


def add_congestion_target(df: pd.DataFrame) -> pd.DataFrame:
    """Data-driven congestion category from the quartiles of traffic_volume (same logic as the brief's bucket())."""
    q1, q2, q3 = np.quantile(df["traffic_volume"].to_numpy(), [0.25, 0.5, 0.75])
    logger.debug("Congestion quartile thresholds: Q1=%.1f, Q2=%.1f, Q3=%.1f", q1, q2, q3)
    v = df["traffic_volume"].to_numpy()
    level = np.select([v <= q1, v <= q2, v <= q3], [0, 1, 2], default=3)
    df["congestion_level"] = level
    df["congestion_category"] = np.array(CONGESTION_LABELS)[level]
    df["is_congested"] = (v > CONGESTION_THRESHOLD_PART1).astype(int)
    counts = df["congestion_category"].value_counts().reindex(CONGESTION_LABELS)
    logger.info("Target added: congestion_category (quartiles of traffic_volume) and is_congested (> %d)",
                CONGESTION_THRESHOLD_PART1)
    logger.debug("Congestion category counts: %s; is_congested share %.4f",
                 counts.to_dict(), df["is_congested"].mean())
    return df


def build_features(clean: pd.DataFrame) -> pd.DataFrame:
    df = clean.copy()
    logger.info("Feature engineering input shape: %d rows x %d columns", *df.shape)
    df = add_time_features(df)
    df = add_weather_features(df)
    df = add_scaled_features(df)
    df = add_congestion_target(df)
    if df.isna().any().any():
        logger.warning("Feature engineering produced %d missing values", int(df.isna().sum().sum()))
    logger.info("Feature engineering output shape: %d rows x %d columns (%d new columns)",
                df.shape[0], df.shape[1], df.shape[1] - clean.shape[1])
    return df
