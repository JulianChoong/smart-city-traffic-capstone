# Part 1 – Data Analytics Insights Report

Smart City Traffic Intelligence Capstone | Author: Julian Choong  
Data: Metro Interstate Traffic Volume, westbound I-94, October 2012 to September 2018  

## 1. The data

The dataset has 48,204 rows and 9 columns of hourly traffic. It loaded into SQLite with no missing values. Three issues affect how the results should be read:

- **Repeated hours:** 7,629 rows repeat an hour because more than one weather label was recorded. There are 40,575 different hours.
- **Impossible readings:** ten temperatures are 0 K and one rainfall value is 9,831.3 mm in an hour.
- **Gaps:** there are no records between August 2014 and June 2015.

The full SQL queries and result screenshots are in the `sql` folder, and the calculations are in the statistics notebook.

## 2. SQL analysis: yearly traffic and holidays (Task 1)

**Table 1: Yearly traffic volume from the SQL queries**

| Year | Total volume | Change | Hours of the year recorded | Average per hour |
|---|---|---|---|---|
| 2012 | 8,208,767 | – | 23.9% | 3,227 |
| 2013 | 28,177,412 | +243.3% | 83.3% | 3,310 |
| 2014 | 15,731,289 | −44.2% | 51.4% | 3,270 |
| 2015 | 14,181,206 | −9.9% | 41.0% | 3,258 |
| 2016 | 29,494,821 | +108.0% | 89.2% | 3,194 |
| 2017 | 35,428,156 | +20.1% | 99.5% | 3,377 |

- **The totals follow the sensor, not the traffic.** Totals rose in 2013, 2016 and 2017 and fell in 2014 and 2015. The share of hours recorded moved the same way. The average per hour stayed between 3,194 and 3,377.
- **2017 is the one real increase.** The average per hour rose 5.7% from 2016. The weekday and weekend averages were also the highest of all six years.

**Table 2: Holiday temperatures**

| Average temperature | 2015 | 2016 | 2017 |
|---|---|---|---|
| New Year's Day | No data (sensor gap) | −6.1 °C | −3.1 °C |
| Labor Day | 22.2 °C | 21.9 °C | 18.1 °C |

New Year's Day was 3 °C warmer in 2017 than in 2016. Labor Day was almost 4 °C cooler. These changes do not appear relevant to traffic. Labor Day 2017 was the cooler one, yet it had more traffic than 2016. The holiday itself matters far more, because these days carried about 33% to 50% less traffic than similar normal days.

## 3. Descriptive statistics and correlation (Task 2)

**Table 3: Traffic volume, vehicles per hour**

| Mean | Median | Standard deviation | Variance | Range |
|---|---|---|---|---|
| 3,259.8 | 3,380 | 1,986.9 | 3,947,615 | 7,280 (0 to 7,280) |

The standard deviation is about 60% of the mean, so traffic varies a lot. Most of this is the daily cycle of quiet nights and busy days. The average hour therefore describes neither state well, and planning should use the time of day.

The correlation between temperature and traffic is 0.130. The direction is positive and the strength is weak. Temperature explains less than 2% of the variation. Correlation does not show causation here, because afternoons are both warmer and busier. When hours are compared only with the same hour of the day, the correlation drops to 0.099.

## 4. Probability of congestion (Task 3)

Congestion means more than 5,500 vehicles in an hour. High temperature means above 292 K.

**Table 4: Probability results**

| P(Congestion) | P(Clear) | P(Congestion and Clear) | P(Clear | Congestion) | P(High temp | Congestion) | Odds ratio, clear vs cloudy |
|---|---|---|---|---|---|
| 0.1473 | 0.2778 | 0.0366 | 0.2483 | 0.2630 | 0.735 |

- **Independence:** P(Congestion) × P(Clear) is 0.0409, but the observed value is 0.0366. Weather and congestion are not fully independent, although the gap is small.
- **Odds ratio:** the odds of congestion are about 26% lower in clear weather than in cloudy weather.
- **Why this is misleading:** skies are clear in 33% of records between 00:00 and 04:59, but in only 22% during weekday peak hours. Clear weather is therefore linked to quiet roads at night. Within the weekday peak hours, the odds ratio is 0.996, so clear and cloudy hours are equally likely to be congested.

## 5. Power BI dashboard (Task 4)

Power Query set the data types, replaced the impossible readings with null, and added Hour, Temperature in Celsius and Traffic Category. The KPI cards show 40,575 hours analysed, an average of 3,260 vehicles per hour and an average of 8.1 °C. Slicers filter by hour range, weather and traffic category.

- **Daily trend:** the average of the daily values was 3,233 in 2015, 3,199 in 2016 and 3,348 in 2017. The 2015 line starts on 11 June because of the gap.
- **Hourly pattern, 2017:** traffic peaks at 16:00 with 5,798 vehicles and at 07:00 with 4,880. The quietest hour is 03:00 with 382.
- **Weather:** Clouds has the highest average at 3,618 and Squall the lowest at 2,062, a difference of 1,557. Squall has only 4 records. Fog, at 2,704, is the lowest among the common conditions.
- **Temperature:** the scatter plot shows no clear line. Traffic is higher above 25 °C, which is mostly summer afternoons. The outliers are hours with almost no vehicles, which suggest road closures or sensor faults.

## 6. What the findings mean together

All four methods point to the same answer. Time of day and day type drive congestion, while weather has a small effect. At weekday peak times (07:00–08:59 and 15:00–17:59), 79% of records are congested. At weekends the figure is 0.4%.

- **Focus on weekday peaks.** Traffic signal plans, response teams and driver messages matter most in these hours.
- **Encourage flexible travel times.** On weekdays in 2017, traffic at 10:00 was 30% lower than at 16:00.
- **Plan holidays separately.** Lower traffic makes them suitable for roadworks.
- **Report averages per hour, not yearly totals.** The totals would wrongly suggest that traffic fell by 44% in 2014.

**Limitations:** the data comes from one sensor in one direction, has long gaps, and cannot prove what causes congestion.

---

## Appendix: evidence

![Figure 1: Full dashboard with KPI cards, slicers and four charts](powerbi/screenshots/02-dashboard-full.png)

*Figure 1: Full dashboard with KPI cards, slicers and four charts*

![Figure 2: Dashboard filtered to 07:00–09:59 and Clear weather](powerbi/screenshots/03-dashboard-filtered.png)

*Figure 2: Dashboard filtered to 07:00–09:59 and Clear weather*

![Figure 3: Power Query with column quality and applied steps](powerbi/screenshots/01-power-query-data-quality.png)

*Figure 3: Power Query with column quality and applied steps*

![Figure 4: SQL Query 1, load check](sql/screenshots/query1-load-check-result.png)

*Figure 4: SQL Query 1, load check*

![Figure 5: SQL Query 2, yearly totals and change](sql/screenshots/query2-yearly-totals-result.png)

*Figure 5: SQL Query 2, yearly totals and change*

![Figure 6: SQL Query 3, hours recorded and average per hour](sql/screenshots/query3-average-per-hour-result.png)

*Figure 6: SQL Query 3, hours recorded and average per hour*

![Figure 7: SQL Query 4, holiday temperatures](sql/screenshots/query4-holiday-temperatures-result.png)

*Figure 7: SQL Query 4, holiday temperatures*

![Figure 8: SQL Query 5, holidays compared with normal days](sql/screenshots/query5-holidays-vs-normal-days-result.png)

*Figure 8: SQL Query 5, holidays compared with normal days*
