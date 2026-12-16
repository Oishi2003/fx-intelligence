from pyspark.sql import functions as F, Window

def silver(raw):
    return (raw.withColumn("day", F.to_date("day"))
        .filter(F.col("day").isNotNull() & F.col("base").rlike("^[A-Z]{3}$") &
                F.col("currency").rlike("^[A-Z]{3}$") & (F.col("rate") > 0) &
                ~F.isnan("rate") & (F.col("rate") < float("inf")))
        .groupBy("day","base","currency").agg(F.max("rate").alias("rate")))

def gold(clean):
    w = Window.partitionBy("base","currency").orderBy("day")
    rolling = w.rowsBetween(-19,-1)
    return (clean.withColumn("previous_rate", F.lag("rate").over(w))
        .withColumn("daily_return", F.col("rate")/F.col("previous_rate")-1)
        .withColumn("volatility", F.stddev_samp("daily_return").over(rolling))
        .withColumn("mean_return", F.avg("daily_return").over(rolling))
        .withColumn("anomaly", F.coalesce(F.abs(F.col("daily_return")-F.col("mean_return")) > 3*F.col("volatility"), F.lit(False))))
