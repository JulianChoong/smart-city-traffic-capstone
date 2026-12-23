# Smart City Traffic Intelligence

AI, ML and Data Science capstone (NUS School of Computing). Author: Julian Choong.

**Acknowledgment:** AI assistance (Claude, by Anthropic) was used to help write the code and draft the analysis and reports
in this project.

**Data:** `data/raw/Metro_Interstate_Traffic_Volume.csv`, 48,204 hourly records of traffic and weather on westbound I-94,
October 2012 to September 2018.

**Accident data:** no real accident dataset was sourced. Part 3 uses the **documented proxy label** from the brief: an
hour is high risk when traffic is High or Severe (quartiles of `traffic_volume`) and the weather is severe
(Thunderstorm, Snow, Squall) or has low visibility (Mist, Fog, Haze, Smoke). It is not a prediction of real accidents.

**Final report:** `Final_Capstone_Report.pdf` in this folder.

## Part 1: Data analytics
| File | Content |
|---|---|
| `part1_data_analytics/sql/queries.sql` | Yearly traffic and holiday temperature queries (SQLite) |
| `part1_data_analytics/statistics/statistics_probability.ipynb` | Descriptive statistics, correlation and probability |
| `part1_data_analytics/powerbi/` | Power BI dashboard, PDF export and screenshots |
| `part1_data_analytics/Part1_Insights_Report.pdf` | Insights report |

## Part 2: Python pipeline
| File | Content |
|---|---|
| `part2_python/pipeline.py` | Loads, checks and cleans the data, with logging |
| `part2_python/feature_engineering.py` | Creates the features for machine learning |
| `part2_python/visualizations.py` | Draws the five figures |
| `part2_python/cli_app/traffic_cli.py` | Command-line application for traffic questions |
| `part2_python/Part2_Report.pdf` | Method and findings report |

More details are in `part2_python/README.md`.

## Part 3: Machine learning and AI
| File | Content |
|---|---|
| `part3_machine_learning/notebooks/task1_supervised_models.ipynb` | Proxy risk classifier and traffic volume regressor |
| `part3_machine_learning/notebooks/task2_clustering_and_rules.ipynb` | K-means and association rules |
| `part3_machine_learning/notebooks/task3_lstm_and_shap.ipynb` | LSTM next-hour forecast and SHAP |
| `part3_machine_learning/notebooks/task4_mlflow_tracking.ipynb` | MLflow, the advanced technique |
| `part3_machine_learning/recommendation_system/task5_recommender.ipynb` | Travel time recommendations |
| `part3_machine_learning/deployment/` | FastAPI mock-up (`app.py`) and test requests |
| `part3_machine_learning/monitoring/task6_monitoring.ipynb` | Drift monitoring with PASS/ALERT |
| `part3_machine_learning/notebooks/task7_responsible_ai_checks.ipynb` | Evidence for the bias report |
| `part3_machine_learning/Bias_Fairness_Report.pdf` | Bias, fairness, governance and sustainability report |

More details, including the run order, MLflow and the API, are in `part3_machine_learning/README.md`.

## How to run
```bash
python -m pip install -r requirements.txt
python part2_python/pipeline.py
```
Then open the Part 3 notebooks in Jupyter and run them in the order given in `part3_machine_learning/README.md`.
