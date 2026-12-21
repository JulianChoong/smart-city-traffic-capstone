# Part 2: Reproducible Traffic Analytics Pipeline (capstone_part2)

This folder cleans the raw traffic data, creates features for machine learning, draws five charts and provides a small
command-line application. The method and findings are in `Part2_Report.docx`.

## Project structure
| File or folder | Content |
|---|---|
| `pipeline.py` | Main script. Loads, checks and cleans the data, then runs the two scripts below |
| `feature_engineering.py` | Creates the time, weather, scaled and congestion features |
| `visualizations.py` | Draws and saves the five figures |
| `cli_app/traffic_cli.py` | Command-line application with six commands |
| `cli_app/app-session.png` | Screenshot of an example session |
| `data/processed/` | `traffic_clean.csv` (40,529 rows, 10 columns) and `traffic_features.csv` (40,529 rows, 48 columns) |
| `figures/` | The five charts |
| `pipeline.log` | Log of a normal run |
| `logs/` | Application log, two error examples and one debug example |
| `Part2_Report.docx` / `.md` | Report |

## How to run
Run all commands from the main project folder, one level above `part2_python`.

```bash
python -m pip install -r requirements.txt
python part2_python/pipeline.py
```

The second command recreates the processed data, the five figures and `pipeline.log`.

| Option | Effect |
|---|---|
| `--debug` | Adds detailed values to the log |
| `--no-figures` | Skips the charts |
| `--input FILE` | Reads a different CSV file |
| `--log-file FILE` | Writes the log to a different file |

## Command-line application
Run the pipeline first, because the application reads the processed data.

```bash
python part2_python/cli_app/traffic_cli.py query --datetime "2017-05-03 08:00"
python part2_python/cli_app/traffic_cli.py peaks --day-type weekday --top 5
python part2_python/cli_app/traffic_cli.py compare
python part2_python/cli_app/traffic_cli.py recommend --day-type weekday --earliest 9 --latest 14
python part2_python/cli_app/traffic_cli.py weather --condition Snow
python part2_python/cli_app/traffic_cli.py day --date 2017-07-04
```

| Command | Answer |
|---|---|
| `query` | Traffic and weather at one date and time |
| `peaks` | Busiest hours |
| `compare` | Weekdays, weekends and holidays side by side |
| `recommend` | Best hour to travel in a time range |
| `weather` | Traffic under one weather condition |
| `day` | Traffic for each hour of one date |

Invalid input, such as a malformed date, gives one ERROR line instead of a traceback.

## Logging
Each module uses `logging.getLogger(__name__)`. Only `pipeline.py` and `traffic_cli.py` set up the handlers, which write to
the console and to a file. The pipeline writes to `pipeline.log` and the application writes to `logs/cli_app.log`.

Each line has the format `date time | level | module | message`.

| Level | Meaning in this project |
|---|---|
| DEBUG | Intermediate values, such as the quartile limits. Shown only with `--debug` |
| INFO | Normal progress, such as data loaded or a figure saved |
| WARNING | Rows removed, changed or imputed, with the number of rows and the reason |
| ERROR | The pipeline cannot continue, or the application received invalid input |

## Congestion category
The quartiles of `traffic_volume` split the hours into four equal groups.

| Category | Vehicles per hour |
|---|---|
| Low | Up to 1,257 |
| Medium | 1,258 to 3,433 |
| High | 3,434 to 4,954 |
| Severe | Above 4,954 |

A separate column, `is_congested`, marks hours above 5,500 vehicles. This is the definition of congestion used in Part 1.
