# Part 3: Machine Learning and AI – an Intelligent Mobility Solution (capstone_part3)

## Accident data: documented proxy, not a real accident dataset
**No real accident dataset was sourced.** The classification task uses the proxy label given in the brief:

- `congestion_category` = quartile group of `traffic_volume` (Low, Medium, High, Severe);
- `high_risk = 1` when the category is **High or Severe** and the weather is **severe** (Thunderstorm, Snow, Squall)
  or has **low visibility** (Mist, Fog, Haze, Smoke).

This gives 3,191 high-risk hours (7.87%). The label shows exposure to risk (many vehicles in poor weather). It must not
be read as a prediction of real accidents. Its risks are described in `Bias_Fairness_Report.pdf`.

## Project structure
| Folder or file | Content | Brief task |
|---|---|---|
| `notebooks/task1_supervised_models.ipynb` | Proxy label, classification and regression, MLflow runs and model versions | 1, 6.1 |
| `notebooks/task2_clustering_and_rules.ipynb` | K-means on traffic conditions and association rules | 2 |
| `notebooks/task3_lstm_and_shap.ipynb` | LSTM next-hour forecast and SHAP explanations | 3 |
| `notebooks/task4_mlflow_tracking.ipynb` | MLflow (the advanced technique): runs compared, model versions, champion loaded by alias | 4, 6.2 |
| `recommendation_system/task5_recommender.ipynb` | Travel time recommendation system | 5 |
| `deployment/app.py` | FastAPI mock-up serving the two champion models | 6.3 |
| `deployment/task6_try_api.ipynb` | Test requests to the API | 6.3 |
| `monitoring/task6_monitoring.ipynb` | Error and feature drift checks with a PASS/ALERT board | 6.4, 6.5 |
| `notebooks/task7_responsible_ai_checks.ipynb` | Coverage, proxy label, errors by condition, resources | 7 |
| `mlflow/` | MLflow tracking store (`mlflow.db`) and saved model versions | 4, 6.1, 6.2 |
| `models/` | Champion models and `model_info.json` (feature list) | – |
| `results/`, `figures/` | Result tables and figures used in the reports | – |
| `logs/` | One log file per notebook, plus `api.log` (names follow the first run, for example `1_supervised_models.log` for Task 1) | – |
| `Bias_Fairness_Report.pdf` | Bias, fairness, governance and sustainability report | 7 |

The Final Capstone Report is in the main project folder. MLflow tracking (Task 4) happens inside the Task 1, 2, 3 and 6
notebooks, and the Task 4 notebook reads it back.

## How to run
The notebooks read the Part 2 features, so run `python part2_python/pipeline.py` first if
`part2_python/data/processed/traffic_features.csv` does not exist.

Open the notebooks in Jupyter and run them in task order, because later notebooks use the models and results of
earlier ones:

1. `notebooks/task1_supervised_models.ipynb`
2. `notebooks/task2_clustering_and_rules.ipynb`
3. `notebooks/task3_lstm_and_shap.ipynb`
4. `recommendation_system/task5_recommender.ipynb`
5. `monitoring/task6_monitoring.ipynb`
6. `deployment/task6_try_api.ipynb`
7. `notebooks/task7_responsible_ai_checks.ipynb`
8. `notebooks/task4_mlflow_tracking.ipynb` (reads MLflow, so it runs last)

Running the Task 1 notebook again adds new MLflow runs and model versions. To start completely fresh, delete the `mlflow`
folder first.

**MLflow dashboard:** from the `part3_machine_learning/mlflow` folder, run
`mlflow ui --backend-store-uri sqlite:///mlflow.db` and open http://127.0.0.1:5000.

**API in a browser:** from the `part3_machine_learning/deployment` folder, run `python -m uvicorn app:app` and open
http://127.0.0.1:8000/docs. Example request for `/predict`:
```json
{"date_time": "2018-05-02 08:00", "temp_c": 12, "clouds_all": 1, "weather_main": "Clear"}
```

## Logging
Each notebook and `app.py` uses `logging.getLogger(__name__)` with one handler for the screen and one for a log file in
`logs/`. The format is `date time | level | module | message`.

| Level | Used for |
|---|---|
| INFO | Data loaded, model trained and scored, model or figure saved, monitoring month PASS |
| WARNING | A monitoring month gets ALERT |
| ERROR | Invalid input to the recommender or the API |

`print()` is used only for the plain-language answers of the recommender.
