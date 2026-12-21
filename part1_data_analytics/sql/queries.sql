/* Created by: Julian Choong
   Description: Part 1, Task 1 - SQL-based traffic analysis */

-- Query 1: Check that all rows were loaded
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT date_time) AS different_hours,
    MIN(date_time) AS first_record,
    MAX(date_time) AS last_record
FROM traffic;

-- Query 2: Total traffic per year and the change from the year before
WITH yearly AS (
    SELECT
        strftime('%Y', date_time) AS year,
        SUM(traffic_volume) AS total_volume
    FROM traffic
    WHERE strftime('%Y', date_time) BETWEEN '2012' AND '2017'
    GROUP BY year
)
SELECT
    year,
    total_volume,
    total_volume - LAG(total_volume) OVER (ORDER BY year) AS change,
    ROUND(100.0 * (total_volume - LAG(total_volume) OVER (ORDER BY year))
          / LAG(total_volume) OVER (ORDER BY year), 1) AS percent_change
FROM yearly
ORDER BY year;

-- Query 3: Hours recorded and average traffic per hour (each hour counted once)
WITH hourly AS (
    SELECT
        date_time,
        AVG(traffic_volume) AS volume
    FROM traffic
    GROUP BY date_time
)
SELECT
    strftime('%Y', date_time) AS year,
    COUNT(*) AS hours_recorded,
    ROUND(100.0 * COUNT(*) / CASE WHEN strftime('%Y', date_time) IN ('2012', '2016') THEN 8784 ELSE 8760 END, 1) AS percent_of_year,
    ROUND(AVG(volume), 0) AS avg_per_hour,
    ROUND(AVG(CASE WHEN strftime('%w', date_time) NOT IN ('0', '6') THEN volume END), 0) AS avg_weekday,
    ROUND(AVG(CASE WHEN strftime('%w', date_time) IN ('0', '6') THEN volume END), 0) AS avg_weekend
FROM hourly
WHERE strftime('%Y', date_time) BETWEEN '2012' AND '2017'
GROUP BY year
ORDER BY year;

-- Query 4: Temperature and traffic on New Year's Day and Labor Day (each hour counted once)
WITH hourly AS (
    SELECT
        date_time,
        AVG(temp) AS temp,
        AVG(traffic_volume) AS volume
    FROM traffic
    WHERE temp > 0
    GROUP BY date_time
)
SELECT
    CASE WHEN strftime('%m', date_time) = '01' THEN 'New Year''s Day' ELSE 'Labor Day' END AS holiday_name,
    strftime('%Y', date_time) AS year,
    COUNT(*) AS hours_recorded,
    ROUND(AVG(temp) - 273.15, 1) AS avg_temp_c,
    ROUND(AVG(volume), 0) AS avg_traffic
FROM hourly
WHERE date(date_time) IN ('2015-01-01', '2016-01-01', '2017-01-01',
                          '2015-09-07', '2016-09-05', '2017-09-04')
GROUP BY holiday_name, year
ORDER BY holiday_name DESC, year;

-- Query 5: Traffic on each holiday compared with normal days (same weekday, month and year)
WITH holiday_calendar (holiday, day) AS (
    VALUES
        ('New Years Day', '2016-01-01'),
        ('New Years Day', '2017-01-02'),
        ('Labor Day', '2015-09-07'),
        ('Labor Day', '2016-09-05'),
        ('Labor Day', '2017-09-04')
),
hourly AS (
    SELECT
        date_time,
        AVG(temp) AS temp,
        MAX(traffic_volume) AS traffic_volume
    FROM traffic
    GROUP BY date_time
),
day_stats AS (
    SELECT
        DATE(date_time) AS day,
        COUNT(*) AS hours_recorded,
        AVG(temp) - 273.15 AS avg_temp_c,
        AVG(traffic_volume) AS avg_volume_per_hour
    FROM hourly
    GROUP BY DATE(date_time)
)
SELECT
    c.holiday,
    c.day,
    ROUND(h.avg_temp_c, 1) AS holiday_avg_temp_c,
    ROUND(h.avg_volume_per_hour, 0) AS holiday_avg_volume,
    COUNT(n.day) AS comparison_days,
    ROUND(AVG(n.avg_temp_c), 1) AS normal_day_avg_temp_c,
    ROUND(AVG(n.avg_volume_per_hour), 0) AS normal_day_avg_volume,
    ROUND(100.0 * (h.avg_volume_per_hour - AVG(n.avg_volume_per_hour)) / AVG(n.avg_volume_per_hour), 1) AS holiday_vs_normal_pct
FROM holiday_calendar AS c
INNER JOIN day_stats AS h
    ON h.day = c.day
LEFT JOIN day_stats AS n
    ON strftime('%Y-%m', n.day) = strftime('%Y-%m', c.day)
   AND strftime('%w', n.day) = strftime('%w', c.day)
   AND n.day <> c.day
   AND n.hours_recorded >= 20
   AND n.day NOT IN (SELECT day FROM holiday_calendar)
   AND n.day NOT IN (SELECT DATE(date_time) FROM traffic WHERE holiday <> 'None')
GROUP BY c.holiday, c.day
ORDER BY c.holiday DESC, c.day;
