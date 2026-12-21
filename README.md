# Smart City Traffic Intelligence

AI, ML and Data Science capstone (NUS School of Computing). Author: Julian Choong.

**Acknowledgment:** AI assistance (Claude, by Anthropic) was used to write the code, analysis and reports in this project.
The author ran the SQL queries, the notebook and the Python scripts, and built the Power BI dashboard with step-by-step
guidance from Claude.

**Data:** `data/raw/Metro_Interstate_Traffic_Volume.csv`, 48,204 hourly records of traffic and weather on westbound I-94,
October 2012 to September 2018.

## Part 1: Data analytics
| File | Content |
|---|---|
| `part1_data_analytics/sql/queries.sql` | Yearly traffic and holiday temperature queries (SQLite) |
| `part1_data_analytics/statistics/statistics_probability.ipynb` | Descriptive statistics, correlation and probability |
| `part1_data_analytics/powerbi/` | Power BI dashboard, PDF export and screenshots |
| `part1_data_analytics/Part1_Insights_Report.docx` | Insights report |

## Part 2: Python pipeline
| File | Content |
|---|---|
| `part2_python/pipeline.py` | Loads, checks and cleans the data, with logging |
| `part2_python/feature_engineering.py` | Creates the features for machine learning |
| `part2_python/visualizations.py` | Draws the five figures |
| `part2_python/cli_app/traffic_cli.py` | Command-line application for traffic questions |
| `part2_python/Part2_Report.docx` | Method and findings report |

To run Part 2:
```bash
python -m pip install -r requirements.txt
python part2_python/pipeline.py
```
More details are in `part2_python/README.md`.
