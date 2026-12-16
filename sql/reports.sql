SELECT currency, count(*) AS observations, avg(rate) AS mean_rate, max(volatility) AS peak_volatility FROM fx_rates GROUP BY currency;
SELECT * FROM fx_rates WHERE anomaly ORDER BY day DESC;
