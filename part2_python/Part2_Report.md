# Part 2 – Reproducible Traffic Analytics Pipeline

Smart City Traffic Intelligence Capstone | Author: Julian Choong  
Folder: part2_python (capstone_part2)  

## 1. Data pipeline (Task 1)

`pipeline.py` runs the whole workflow: load, check the schema, clean, create features and draw the figures. File and parsing errors are caught with specific `try/except` blocks. If the pipeline cannot continue, it logs an ERROR with the details and exits cleanly. Two example logs in the `logs` folder show a missing file and a file with the wrong columns.

**Table 1: Cleaning steps and results**

| Step | Result in pipeline.log | Level |
|---|---|---|
| Load the CSV | 48,204 rows and 9 columns | INFO |
| Check the schema | All 9 expected columns present | INFO |
| Standardise weather text | 1,730 rows changed, such as Sky is Clear to sky is clear | WARNING |
| Remove exact duplicates | 17 rows removed | WARNING |
| Merge repeated hours | 7,612 rows removed, keeping the most severe weather label | WARNING |
| Fill in the holiday flag | 1,150 rows, because the raw file marks only midnight | WARNING |
| Find impossible values | 10 temperatures of 0 K and 1 rainfall of 9,831.3 mm | WARNING |
| Remove very low volumes | 46 rows below 100 vehicles, likely closures or sensor faults | WARNING |
| Impute with the median | A loop fills each value with the median of its own month and year | WARNING |
| Final dataset | 40,529 rows and 10 columns, no missing values | INFO |

The monthly median was chosen because one average for the whole dataset would mix winter and summer. Gaps in the record are logged but not filled, so no traffic data is invented.

## 2. Feature engineering (Task 2)

The dataset grows from 10 to 48 columns. Both shapes are logged at INFO level.

- **Time:** hour, day of week, month, weekend, holiday and rush hour. Hour, day and month also have sine and cosine versions, so that 23:00 sits next to 00:00.
- **Weather:** one column for each weather type, a severity score from 0 to 5, and indicators such as low visibility.
- **Scaled values:** temperature uses the Z-score. Cloud cover and rainfall use min-max scaling. Rainfall is log-transformed first because a few values are very large.
- **Congestion category:** the quartiles of traffic volume split the hours into four equal groups. Low is up to 1,257, Medium up to 3,433, High up to 4,954, and Severe is above that. The quartile values are logged at DEBUG level only.

## 3. What the figures show (Task 3)

- **Figure 1, traffic by hour:** working days have two peaks, about 6,180 vehicles at 07:00 and 6,325 at 16:00. Weekends and holidays stay below 4,500.
- **Figure 2, distribution:** there are several humps rather than one bell curve. Night and day behave like two different roads.
- **Figure 3, severe congestion:** it is concentrated on weekdays at 06:00–08:59 and 15:00–17:59, where about 90% of hours are in the Severe group. Across all weekend hours, the figure is 3%.
- **Figure 4, weather:** the raw averages differ, but mostly because of the time of day. On working days between 06:00 and 18:59, only snow clearly lowers traffic, by 8% compared with clear weather.
- **Figure 5, temperature:** the link is weak, with a correlation of 0.142 after cleaning. Traffic rises only on hot afternoons and drops in extreme cold.

## 4. Command-line application (Task 4)

`traffic_cli.py` answers six commands: traffic at a date and time, busiest hours, weekday against weekend, recommended travel time, traffic by weather, and a full day. For a weekday trip between 09:00 and 14:59, it recommends 10:00 to 11:00. Each command and its arguments are logged. A wrong date gives one clear ERROR message instead of a traceback. Figure 6 shows an example session.

## 5. Logging, Git and reproducibility (Task 5)

Every module uses `logging.getLogger(__name__)`. Only the entry scripts set up the console and file handlers. Each line shows the time, level, module and message. `print()` is used only for the answers of the application. The work was committed to Git task by task, and the README explains how to run everything.

## 6. Conclusion

The pipeline turns 48,204 raw rows into 40,529 clean hourly records, and every change can be traced in the log. The main finding agrees with Part 1: traffic depends mostly on the hour and the type of day. The same features are reused in Part 3 for the models, the API and the recommendation system.

---

## Appendix: figures

![Figure 1: Traffic by hour for working days, weekends and holidays](figures/fig1_hourly_profile_daytype.png)

*Figure 1: Traffic by hour for working days, weekends and holidays*

![Figure 2: Distribution of hourly traffic with the quartile limits](figures/fig2_volume_distribution_quartiles.png)

*Figure 2: Distribution of hourly traffic with the quartile limits*

![Figure 3: Share of hours with severe congestion by weekday and hour](figures/fig3_severe_congestion_heatmap.png)

*Figure 3: Share of hours with severe congestion by weekday and hour*

![Figure 4: Average traffic by weather, all hours and working days only](figures/fig4_weather_impact.png)

*Figure 4: Average traffic by weather, all hours and working days only*

![Figure 5: Temperature and traffic volume](figures/fig5_temperature_vs_traffic.png)

*Figure 5: Temperature and traffic volume*

![Figure 6: Example session of the application, including a rejected date](cli_app/app-session.png)

*Figure 6: Example session of the application, including a rejected date*
