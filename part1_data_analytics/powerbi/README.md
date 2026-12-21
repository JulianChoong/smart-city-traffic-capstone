# Power BI Traffic Dashboard

| File | Content |
|---|---|
| `traffic_dashboard.pbix` | Power BI Desktop file with the dashboard |
| `traffic_dashboard.pdf` | PDF export of the dashboard |
| `screenshots/` | Power Query steps, full dashboard and filtered dashboard |

## Data preparation
- 48,204 rows were loaded and the data types were checked.
- Ten temperatures of 0 K and one rainfall value of 9,831.3 mm were replaced with blanks.
- Date, Year, Hour, Temp (°C) and Traffic Category columns were added.
- Traffic Category: Low is below 4,500, Medium is 4,500 to 5,500, High is above 5,500.