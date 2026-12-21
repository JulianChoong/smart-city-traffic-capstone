"""Part 2 – Task 4: mini traffic analytics command-line application.

Queries the processed dataset produced by pipeline.py (data/processed/traffic_features.csv).

Commands
  query      traffic and weather for a specific date/time          query --datetime "2017-05-03 08:00"
  peaks      busiest hours on average (high-traffic periods)        peaks --day-type weekday --top 5
  compare    working day vs weekend vs holiday traffic              compare
  recommend  best (lowest-traffic) travel window                    recommend --day-type weekday --earliest 6 --latest 20 --window 2
  weather    traffic and congestion odds for a weather condition    weather --condition Snow --hour 8
  day        hour-by-hour profile of one date                       day --date 2017-12-25

Logging: every command and its arguments are logged at INFO to logs/cli_app.log; invalid input is
logged as a clear ERROR (no traceback) and the app exits with code 2. Answers are printed to stdout.
Add --verbose to also see INFO messages on the console.
"""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

APP_DIR = Path(__file__).resolve().parent
PART2 = APP_DIR.parent
DATA = PART2 / "data" / "processed" / "traffic_features.csv"
LOG_FILE = PART2 / "logs" / "cli_app.log"
DATETIME_FORMATS = ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H", "%d/%m/%Y %H:%M")
DAY_TYPES = ("weekday", "weekend", "holiday", "all")
WEATHER = ("Clear", "Clouds", "Drizzle", "Fog", "Haze", "Mist", "Rain", "Smoke", "Snow", "Squall", "Thunderstorm")


class UserInputError(Exception):
    """Invalid user input: reported as a clean ERROR message."""


class LoggingArgumentParser(argparse.ArgumentParser):
    """argparse normally prints usage and exits; this also writes the error to the log."""

    def error(self, message):
        logger.error("Invalid command line: %s", message)
        self.print_usage(sys.stderr)
        sys.exit(2)


# ----------------------------------------------------------------------------- helpers
def configure_logging(verbose: bool) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s | %(levelname)-8s | %(module)s | %(message)s", "%Y-%m-%d %H:%M:%S")
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(logging.INFO)
    fh = logging.FileHandler(LOG_FILE, encoding="utf-8")
    fh.setLevel(logging.INFO)
    ch = logging.StreamHandler(sys.stderr)
    ch.setLevel(logging.INFO if verbose else logging.WARNING)
    for h in (fh, ch):
        h.setFormatter(fmt)
        root.addHandler(h)


def load_data(path: Path = DATA) -> pd.DataFrame:
    try:
        df = pd.read_csv(path, parse_dates=["date_time"], keep_default_na=False, na_values=[""])  # keep the label "None"
    except FileNotFoundError as exc:
        raise UserInputError(f"Processed data not found at {path.name}. Run 'python part2_python/pipeline.py' first.") from exc
    logger.info("Loaded %d processed hourly records", len(df))
    return df


def parse_datetime(text: str) -> datetime:
    for fmt in DATETIME_FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt)
        except ValueError:
            continue
    raise UserInputError(f"'{text}' is not a valid date/time. Use YYYY-MM-DD HH:MM, e.g. 2017-05-03 08:00")


def parse_date(text: str) -> pd.Timestamp:
    try:
        return pd.Timestamp(datetime.strptime(text.strip(), "%Y-%m-%d"))
    except ValueError as exc:
        raise UserInputError(f"'{text}' is not a valid date. Use YYYY-MM-DD, e.g. 2017-12-25") from exc


def check_hour(name: str, value: int) -> int:
    if not 0 <= value <= 23:
        raise UserInputError(f"--{name} must be an hour between 0 and 23 (got {value})")
    return value


def filter_day_type(df: pd.DataFrame, day_type: str) -> pd.DataFrame:
    if day_type == "weekday":
        return df[(df["is_weekend"] == 0) & (df["is_holiday"] == 0)]
    if day_type == "weekend":
        return df[(df["is_weekend"] == 1) & (df["is_holiday"] == 0)]
    if day_type == "holiday":
        return df[df["is_holiday"] == 1]
    return df


def match_weather(text: str) -> str:
    for w in WEATHER:
        if w.lower() == text.strip().lower():
            return w
    raise UserInputError(f"Unknown weather condition '{text}'. Choose from: {', '.join(WEATHER)}")


def hourly_profile(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("hour").agg(avg_volume=("traffic_volume", "mean"),
                                  p_severe=("congestion_level", lambda s: (s == 3).mean()),
                                  hours=("traffic_volume", "size"))


# ----------------------------------------------------------------------------- commands
def cmd_query(df, args):
    when = pd.Timestamp(parse_datetime(args.datetime)).floor("h")
    row = df[df["date_time"] == when]
    if row.empty:
        near = df.iloc[(df["date_time"] - when).abs().argsort()[:1]]
        gap_h = abs((near["date_time"].iloc[0] - when) / pd.Timedelta(hours=1))
        logger.warning("No record for %s; nearest record is %.0f h away", when, gap_h)
        print(f"No traffic record for {when:%Y-%m-%d %H:%M} (the sensor has gaps). "
              f"Nearest record: {near['date_time'].iloc[0]:%Y-%m-%d %H:%M}, {gap_h:.0f} h away.")
        if gap_h > 3:
            return 0
        row = near
    r = row.iloc[0]
    typical = df[(df["hour"] == r["hour"]) & (df["day_of_week"] == r["day_of_week"])]["traffic_volume"].mean()
    print(f"{r['date_time']:%A %Y-%m-%d %H:%M}")
    print(f"  Traffic volume : {int(r['traffic_volume']):,} vehicles/hour ({r['congestion_category']} congestion; "
          f"typical for this weekday/hour: {typical:,.0f})")
    print(f"  Weather        : {r['weather_main']} ({r['weather_description']}), {r['temp_c']:.1f} °C, "
          f"cloud {int(r['clouds_all'])}%, rain {r['rain_1h']:.2f} mm")
    print(f"  Holiday        : {r['holiday']}")
    return 0


def cmd_peaks(df, args):
    if args.top < 1 or args.top > 24:
        raise UserInputError("--top must be between 1 and 24")
    prof = hourly_profile(filter_day_type(df, args.day_type)).sort_values("avg_volume", ascending=False).head(args.top)
    print(f"Top {args.top} busiest hours ({args.day_type}):")
    print(f"  {'Hour':<12}{'Avg vehicles/h':>15}{'P(Severe)':>11}")
    for h, r in prof.iterrows():
        print(f"  {h:02d}:00-{h:02d}:59 {r['avg_volume']:>14,.0f}{r['p_severe']:>11.0%}")
    return 0


def cmd_compare(df, args):
    print(f"{'Day type':<10}{'Hours':>8}{'Avg veh/h':>11}{'Peak hour':>11}{'Peak avg':>10}{'% hours >5,500':>16}")
    for dt in ("weekday", "weekend", "holiday"):
        d = filter_day_type(df, dt)
        prof = hourly_profile(d)
        peak = prof["avg_volume"].idxmax()
        print(f"{dt:<10}{len(d):>8,}{d['traffic_volume'].mean():>11,.0f}{peak:>8d}:00{prof['avg_volume'].max():>10,.0f}"
              f"{d['is_congested'].mean():>16.1%}")
    wd, we = filter_day_type(df, "weekday"), filter_day_type(df, "weekend")
    print(f"Working days carry {wd['traffic_volume'].mean() / we['traffic_volume'].mean() - 1:+.0%} more traffic per hour "
          f"than weekends, concentrated in the 06-08 h and 15-17 h commuter peaks.")
    return 0


def cmd_recommend(df, args):
    earliest, latest = check_hour("earliest", args.earliest), check_hour("latest", args.latest)
    if args.window < 1 or args.window > 6:
        raise UserInputError("--window must be 1 to 6 hours")
    if latest - earliest + 1 < args.window:
        raise UserInputError(f"The range {earliest:02d}:00-{latest:02d}:59 is shorter than a {args.window} h window")
    d = filter_day_type(df, args.day_type)
    if args.weather:
        w = match_weather(args.weather)
        dw = d[d["weather_main"] == w]
        if len(dw) < 200:
            logger.warning("Only %d hours with %s on %s; falling back to all weather", len(dw), w, args.day_type)
        else:
            d = dw
    prof = hourly_profile(d)
    options = []
    for start in range(earliest, latest - args.window + 2):
        hrs = list(range(start, start + args.window))
        options.append((prof.loc[hrs, "avg_volume"].mean(), prof.loc[hrs, "p_severe"].mean(), start))
    options.sort()
    best_avg, best_sev, best = options[0]
    worst_avg, _, worst = options[-1]
    cond = f" in {args.weather.title()} weather" if args.weather else ""
    print(f"For a {args.day_type} journey{cond} between {earliest:02d}:00 and {latest + 1:02d}:00, consider travelling "
          f"{best:02d}:00-{best + args.window:02d}:00, when historical traffic averages {best_avg:,.0f} vehicles/hour "
          f"(chance of severe congestion {best_sev:.0%}).")
    print(f"Avoid {worst:02d}:00-{worst + args.window:02d}:00 (average {worst_avg:,.0f} vehicles/hour, "
          f"{worst_avg / best_avg - 1:.0%} more traffic than the recommended window).")
    return 0


def cmd_weather(df, args):
    w = match_weather(args.condition)
    d = df if args.hour is None else df[df["hour"] == check_hour("hour", args.hour)]
    sub, clear = d[d["weather_main"] == w], d[d["weather_main"] == "Clear"]
    if sub.empty:
        print(f"No records with {w} weather{'' if args.hour is None else f' at {args.hour:02d}:00'}.")
        return 0
    at = "" if args.hour is None else f" at {args.hour:02d}:00"
    print(f"{w}{at}: {len(sub):,} hours, average {sub['traffic_volume'].mean():,.0f} vehicles/hour "
          f"(Clear: {clear['traffic_volume'].mean():,.0f}); P(volume > 5,500) = {sub['is_congested'].mean():.1%} "
          f"(Clear: {clear['is_congested'].mean():.1%}); average temperature {sub['temp_c'].mean():.1f} °C.")
    if args.hour is None:
        print("Note: all-hours averages mix day and night; add --hour for a like-for-like comparison.")
    return 0


def cmd_day(df, args):
    day = parse_date(args.date)
    d = df[df["date_time"].dt.normalize() == day].sort_values("date_time")
    if d.empty:
        print(f"No records for {day:%Y-%m-%d} (outside the data range or a sensor gap).")
        return 0
    print(f"{day:%A %Y-%m-%d}: {len(d)} hours recorded, holiday = {d['holiday'].iloc[0]}, "
          f"total {d['traffic_volume'].sum():,} vehicles, busiest {d.loc[d['traffic_volume'].idxmax(), 'hour']:02d}:00")
    for _, r in d.iterrows():
        bar = "#" * int(r["traffic_volume"] / 250)
        print(f"  {int(r['hour']):02d}:00 {int(r['traffic_volume']):>5,} {r['weather_main']:<12} {bar}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = LoggingArgumentParser(prog="traffic_cli", description="Query I-94 traffic history (processed data).")
    p.add_argument("--verbose", action="store_true", help="show INFO log messages on the console")
    sub = p.add_subparsers(dest="command", required=True, parser_class=LoggingArgumentParser)
    s = sub.add_parser("query", help="traffic and weather at a specific date/time")
    s.add_argument("--datetime", required=True, help='e.g. "2017-05-03 08:00"')
    s = sub.add_parser("peaks", help="busiest hours of the day")
    s.add_argument("--day-type", choices=DAY_TYPES, default="weekday")
    s.add_argument("--top", type=int, default=5)
    sub.add_parser("compare", help="compare working days, weekends and holidays")
    s = sub.add_parser("recommend", help="recommend a low-traffic travel window")
    s.add_argument("--day-type", choices=DAY_TYPES, default="weekday")
    s.add_argument("--earliest", type=int, default=6, help="earliest departure hour (0-23)")
    s.add_argument("--latest", type=int, default=20, help="latest hour slot to consider (0-23); 20 = trips up to 21:00")
    s.add_argument("--window", type=int, default=1, help="window length in hours (1-6)")
    s.add_argument("--weather", help="optional weather condition, e.g. Snow")
    s = sub.add_parser("weather", help="traffic for a weather condition")
    s.add_argument("--condition", required=True)
    s.add_argument("--hour", type=int)
    s = sub.add_parser("day", help="hour-by-hour profile of one date")
    s.add_argument("--date", required=True, help="YYYY-MM-DD")
    return p


COMMANDS = {"query": cmd_query, "peaks": cmd_peaks, "compare": cmd_compare,
            "recommend": cmd_recommend, "weather": cmd_weather, "day": cmd_day}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    configure_logging("--verbose" in argv)
    args = build_parser().parse_args(argv)
    arguments = {k: v for k, v in vars(args).items() if k not in ("command", "verbose")}
    logger.info("Command invoked: %s with arguments %s", args.command, arguments)
    try:
        df = load_data()
        code = COMMANDS[args.command](df, args)
    except UserInputError as exc:
        logger.error("Invalid input for '%s': %s", args.command, exc)
        return 2
    except (OSError, ValueError, KeyError) as exc:
        logger.error("Command '%s' failed: %s", args.command, exc)
        return 1
    logger.info("Command %s completed", args.command)
    return code


if __name__ == "__main__":
    sys.exit(main())
