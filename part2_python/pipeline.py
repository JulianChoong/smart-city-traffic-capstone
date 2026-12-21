"""Part 2 – Task 1: reproducible traffic data pipeline (entry point).

Stages: load raw CSV -> validate schema -> clean (one logged step each) -> save the cleaned
data -> feature engineering (feature_engineering.py) -> figures (visualizations.py).

Logging is configured ONLY here (the entry point): console + ``pipeline.log``.
Other modules just call ``logging.getLogger(__name__)``.

Usage (from the repository root or from part2_python/):
    python part2_python/pipeline.py                 # normal run (INFO and above)
    python part2_python/pipeline.py --debug         # also DEBUG intermediate values
    python part2_python/pipeline.py --input other.csv --log-file my.log
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DEFAULT_INPUT = REPO / "data" / "raw" / "Metro_Interstate_Traffic_Volume.csv"
PROCESSED_DIR = HERE / "data" / "processed"
FIGURES_DIR = HERE / "figures"
DEFAULT_LOG = HERE / "pipeline.log"

EXPECTED_COLUMNS = {
    "holiday": "text", "temp": "numeric", "rain_1h": "numeric", "snow_1h": "numeric",
    "clouds_all": "numeric", "weather_main": "text", "weather_description": "text",
    "date_time": "datetime", "traffic_volume": "numeric",
}
DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"

# Physically plausible ranges. Values outside are sensor errors, not weather.
PLAUSIBLE = {
    "temp": (220.0, 330.0),        # Kelvin: about -53 °C to +57 °C (0 K readings are impossible)
    "rain_1h": (0.0, 300.0),       # mm per hour: the world record is ~305 mm/h, so 9,831 mm is impossible
    "snow_1h": (0.0, 50.0),        # mm per hour
    "clouds_all": (0.0, 100.0),    # percent
}
MIN_PLAUSIBLE_VOLUME = 100        # vehicles/hour on an interstate; lower = closure or sensor outage

# Ordinal severity, used to keep the most informative label when one hour has several weather rows
WEATHER_SEVERITY = {"Clear": 0, "Clouds": 1, "Haze": 2, "Mist": 2, "Drizzle": 2, "Smoke": 2,
                    "Fog": 3, "Rain": 3, "Snow": 4, "Thunderstorm": 4, "Squall": 5}


class PipelineError(Exception):
    """Raised when the pipeline cannot continue (bad file, schema, or no data left)."""


# --------------------------------------------------------------------------- logging
def configure_logging(debug: bool = False, log_file: Path = DEFAULT_LOG) -> None:
    """Console + file handlers with one formatter (time | level | module | message)."""
    level = logging.DEBUG if debug else logging.INFO
    fmt = logging.Formatter("%(asctime)s | %(levelname)-8s | %(module)-19s | %(message)s",
                            datefmt="%Y-%m-%d %H:%M:%S")
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level)
    console = logging.StreamHandler(sys.stderr)
    file_handler = logging.FileHandler(log_file, mode="w", encoding="utf-8")
    for h in (console, file_handler):
        h.setLevel(level)
        h.setFormatter(fmt)
        root.addHandler(h)
    for noisy in ("matplotlib", "PIL", "fontTools"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


# --------------------------------------------------------------------------- stage 1: load
def load_raw(path: Path) -> pd.DataFrame:
    """Read the raw CSV. 'None' in holiday is a real label, so pandas must not turn it into NaN."""
    try:
        df = pd.read_csv(path, keep_default_na=False, na_values=[""])
    except FileNotFoundError as exc:
        raise PipelineError(f"Input file not found: {path}") from exc
    except PermissionError as exc:
        raise PipelineError(f"No permission to read: {path}") from exc
    except pd.errors.EmptyDataError as exc:
        raise PipelineError(f"Input file is empty: {path}") from exc
    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise PipelineError(f"Input file could not be parsed as CSV: {path}") from exc
    logger.info("Loaded raw file %s: %d rows x %d columns", path.name, len(df), df.shape[1])
    return df


# --------------------------------------------------------------------------- stage 2: schema
def validate_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Runs before any processing: every expected column must be present."""
    missing = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    if missing:
        raise PipelineError(f"Schema validation failed: missing columns {missing}")
    extra = [c for c in df.columns if c not in EXPECTED_COLUMNS]
    if extra:
        logger.warning("Schema: dropping %d unexpected column(s) %s (reason: not part of the agreed schema)",
                       len(extra), extra)
        df = df.drop(columns=extra)
    if df.empty:
        raise PipelineError("Schema validation failed: the file has no data rows")
    logger.info("Schema validated: all %d expected columns present %s", len(EXPECTED_COLUMNS), list(EXPECTED_COLUMNS))
    return df[list(EXPECTED_COLUMNS)].copy()


# --------------------------------------------------------------------------- stage 3: clean
def standardise_categoricals(df: pd.DataFrame) -> pd.DataFrame:
    """Trim spaces and fix inconsistent capitalisation ('Sky is Clear' vs 'sky is clear', 'SQUALLS')."""
    before = df[["holiday", "weather_main", "weather_description"]].copy()
    for col in ("holiday", "weather_main", "weather_description"):
        df[col] = df[col].astype("string").str.strip()
    df["weather_description"] = df["weather_description"].str.lower()
    df["weather_main"] = df["weather_main"].str.title()
    df["holiday"] = df["holiday"].fillna("None").replace({"": "None", "none": "None"})
    for col in ("holiday", "weather_main", "weather_description"):
        changed = int((before[col].astype("string").fillna("<NA>") != df[col].fillna("<NA>")).sum())
        if changed:
            logger.warning("Standardise '%s': %d rows modified (reason: inconsistent case/whitespace or blank label)",
                           col, changed)
        else:
            logger.info("Standardise '%s': no inconsistent values found", col)
    unknown = sorted(set(df["weather_main"].dropna()) - set(WEATHER_SEVERITY))
    if unknown:
        logger.warning("Unknown weather_main labels %s will get the median severity", unknown)
    return df


def coerce_numeric(df: pd.DataFrame) -> pd.DataFrame:
    """Numbers stored as text (or junk) become NaN, so they are imputed later rather than crashing."""
    for col in [c for c, t in EXPECTED_COLUMNS.items() if t == "numeric"]:
        before_na = int(df[col].isna().sum())
        df[col] = pd.to_numeric(df[col], errors="coerce")
        new_na = int(df[col].isna().sum()) - before_na
        if new_na:
            logger.warning("Numeric '%s': %d non-numeric values set to missing (reason: could not parse as number)",
                           col, new_na)
    logger.info("Numeric columns checked: %s", [c for c, t in EXPECTED_COLUMNS.items() if t == "numeric"])
    return df


def parse_datetimes(df: pd.DataFrame) -> pd.DataFrame:
    """Parse date_time strictly; drop rows whose timestamp is invalid (they cannot be placed in time)."""
    parsed = pd.to_datetime(df["date_time"], format=DATETIME_FORMAT, errors="coerce")
    bad = parsed.isna()
    if bad.any():
        logger.warning("Parse date_time: dropped %d rows (reason: invalid or malformed timestamp)", int(bad.sum()))
    df = df.loc[~bad].copy()
    df["date_time"] = parsed[~bad]
    future = df["date_time"] > pd.Timestamp.now()
    if future.any():
        logger.warning("Parse date_time: dropped %d rows (reason: timestamp in the future)", int(future.sum()))
        df = df.loc[~future]
    df = df.sort_values("date_time", kind="stable").reset_index(drop=True)
    logger.info("Parsed date_time: %s to %s (%d rows, sorted chronologically)",
                df["date_time"].min(), df["date_time"].max(), len(df))
    return df


def remove_duplicate_rows(df: pd.DataFrame) -> pd.DataFrame:
    n = int(df.duplicated().sum())
    if n:
        logger.warning("Remove exact duplicates: dropped %d rows (reason: identical in every column)", n)
        df = df.drop_duplicates().reset_index(drop=True)
    else:
        logger.info("Remove exact duplicates: none found")
    return df


def collapse_multi_weather_hours(df: pd.DataFrame) -> pd.DataFrame:
    """One record per hour. The source repeats an hour once per weather label (same traffic_volume).
    Keep the most severe label (most informative for risk), and record how many labels the hour had."""
    counts = df.groupby("date_time")["weather_main"].transform("size")
    n_extra = int(len(df) - df["date_time"].nunique())
    if n_extra == 0:
        logger.info("Collapse repeated hours: every timestamp is unique")
        df["n_weather_labels"] = 1
        return df
    varying = int((df.groupby("date_time")["traffic_volume"].nunique() > 1).sum())
    if varying:
        logger.warning("Collapse repeated hours: %d timestamps have different volumes; the first is kept", varying)
    df = df.assign(n_weather_labels=counts,
                   _sev=df["weather_main"].map(WEATHER_SEVERITY).fillna(2))
    df = (df.sort_values(["date_time", "_sev"], ascending=[True, False], kind="stable")
            .drop_duplicates("date_time", keep="first")
            .drop(columns="_sev").reset_index(drop=True))
    logger.warning("Collapse repeated hours: dropped %d rows (reason: same hour listed once per weather label; "
                   "kept the most severe label, %d hours had 2+ labels)", n_extra, int((df["n_weather_labels"] > 1).sum()))
    return df


def propagate_holiday_flag(df: pd.DataFrame) -> pd.DataFrame:
    """The source flags a holiday only on its 00:00 row. Apply the label to every hour of that date."""
    day = df["date_time"].dt.normalize()
    flagged = df.loc[df["holiday"] != "None"].assign(day=day).groupby("day")["holiday"].first()
    new = day.map(flagged)
    to_fill = new.notna() & (df["holiday"] == "None")
    df.loc[to_fill, "holiday"] = new[to_fill]
    logger.warning("Propagate holiday flag: %d rows modified across %d holiday dates "
                   "(reason: source labels only the 00:00 hour of a holiday)", int(to_fill.sum()), len(flagged))
    return df


def flag_impossible_values(df: pd.DataFrame) -> pd.DataFrame:
    """Out-of-range sensor readings become NaN (imputed next with monthly medians)."""
    for col, (lo, hi) in PLAUSIBLE.items():
        bad = (df[col] < lo) | (df[col] > hi)
        if bad.any():
            sample = sorted(df.loc[bad, col].unique().tolist())[:5]
            logger.warning("Impossible values in '%s': %d rows set to missing for imputation "
                           "(reason: outside plausible range %s-%s; e.g. %s)", col, int(bad.sum()), lo, hi, sample)
            df.loc[bad, col] = np.nan
        else:
            logger.info("Range check '%s': all values within %s-%s", col, lo, hi)
    return df


def drop_implausible_volumes(df: pd.DataFrame) -> pd.DataFrame:
    """Target outliers: < 100 vehicles/hour on an interstate means a closure or sensor outage.
    The target cannot be imputed honestly, so these rows are removed."""
    bad = (df["traffic_volume"] < MIN_PLAUSIBLE_VOLUME) | df["traffic_volume"].isna()
    if bad.any():
        days = sorted(df.loc[bad, "date_time"].dt.date.astype(str).unique())
        logger.warning("Implausible traffic_volume: dropped %d rows (reason: < %d vehicles/hour = likely road closure "
                       "or sensor outage) on %d dates, e.g. %s", int(bad.sum()), MIN_PLAUSIBLE_VOLUME, len(days), days[:4])
        df = df.loc[~bad].reset_index(drop=True)
    return df


def impute_monthly_median(df: pd.DataFrame, columns=("temp", "rain_1h", "snow_1h", "clouds_all")) -> pd.DataFrame:
    """Loop over each (year, month): fill missing values with THAT month's median, not a global one.
    Falls back to the calendar-month median across years if a whole month is missing."""
    ym = df["date_time"].dt.to_period("M")
    cal_month = df["date_time"].dt.month
    for col in columns:
        missing = df[col].isna()
        if not missing.any():
            logger.info("Impute '%s': no missing values", col)
            continue
        for period in sorted(ym[missing].unique()):
            mask = missing & (ym == period)
            value = df.loc[(ym == period) & ~missing, col].median()
            source = f"median of {period}"
            if pd.isna(value):
                value = df.loc[(cal_month == period.month) & ~missing, col].median()
                source = f"median of all {period.strftime('%B')}s"
            df.loc[mask, col] = value
            logger.debug("Impute '%s' %s: %d rows <- %.2f (%s)", col, period, int(mask.sum()), value, source)
        logger.warning("Impute '%s': %d rows imputed (reason: missing or impossible reading; monthly median used)",
                       col, int(missing.sum()))
    return df


def report_time_gaps(df: pd.DataFrame) -> None:
    """Coverage check. Gaps are reported, not filled (inventing whole months of traffic would bias analysis)."""
    gaps = df["date_time"].diff()
    big = gaps[gaps > pd.Timedelta(hours=24)]
    if big.empty:
        logger.info("Time coverage: no gaps longer than 24 hours")
        return
    longest = big.idxmax()
    logger.warning("Time coverage: %d gaps longer than 24 h (largest %s, %s to %s); left as gaps, not imputed",
                   len(big), big.max(), df.loc[longest - 1, "date_time"], df.loc[longest, "date_time"])
    coverage = df["date_time"].nunique() / ((df["date_time"].max() - df["date_time"].min()) / pd.Timedelta(hours=1) + 1)
    logger.info("Time coverage: %d of the possible hourly slots recorded (%.1f%%)", df["date_time"].nunique(), 100 * coverage)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = standardise_categoricals(df)
    df = coerce_numeric(df)
    df = parse_datetimes(df)
    df = remove_duplicate_rows(df)
    df = collapse_multi_weather_hours(df)
    df = propagate_holiday_flag(df)
    df = flag_impossible_values(df)
    df = drop_implausible_volumes(df)
    df = impute_monthly_median(df)
    for col in ("holiday", "weather_main", "weather_description"):
        n = int(df[col].isna().sum())
        if n:
            logger.warning("Missing '%s': %d rows filled with 'Unknown' (reason: blank category)", col, n)
            df[col] = df[col].fillna("Unknown")
    report_time_gaps(df)
    if df.empty:
        raise PipelineError("No rows left after cleaning")
    df["traffic_volume"] = df["traffic_volume"].astype(int)
    logger.info("Cleaning finished: %d rows x %d columns, %d missing values remain",
                len(df), df.shape[1], int(df.isna().sum().sum()))
    return df


# --------------------------------------------------------------------------- run
def run(input_path: Path, make_figures: bool = True) -> pd.DataFrame:
    # imported here so a broken optional module cannot stop logging from being configured
    import feature_engineering
    import visualizations

    raw = load_raw(input_path)
    df = validate_schema(raw)
    df = clean(df)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    clean_path = PROCESSED_DIR / "traffic_clean.csv"
    df.to_csv(clean_path, index=False)
    logger.info("Saved cleaned data to %s", clean_path.relative_to(REPO).as_posix())

    features = feature_engineering.build_features(df)
    feat_path = PROCESSED_DIR / "traffic_features.csv"
    features.to_csv(feat_path, index=False)
    logger.info("Saved ML-ready features to %s", feat_path.relative_to(REPO).as_posix())

    if make_figures:
        paths = visualizations.create_all(features, FIGURES_DIR)
        logger.info("Visualisation stage complete: %d figures saved", len(paths))
    return features


def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Smart-city traffic data pipeline")
    p.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="raw CSV file")
    p.add_argument("--log-file", type=Path, default=DEFAULT_LOG, help="log file (default part2_python/pipeline.log)")
    p.add_argument("--debug", action="store_true", help="log DEBUG intermediate values")
    p.add_argument("--no-figures", action="store_true", help="skip the visualisation stage")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    configure_logging(args.debug, args.log_file)
    sys.path.insert(0, str(HERE))
    logger.info("Pipeline started (input=%s, debug=%s)", args.input.name, args.debug)
    try:
        run(args.input, make_figures=not args.no_figures)
    except PipelineError:
        logger.error("Pipeline stopped: input could not be processed", exc_info=True)
        return 1
    except (OSError, ValueError, KeyError):
        logger.error("Pipeline stopped by a data or file error", exc_info=True)
        return 1
    except Exception:  # last-resort guard so the run always ends with a logged, graceful exit
        logger.error("Pipeline stopped by an unexpected error", exc_info=True)
        return 1
    logger.info("Pipeline finished successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())
