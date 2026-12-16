# Databricks notebook source
# Run from a Git folder containing this repository.
# Uses managed Delta tables; local PostgreSQL export is not part of this notebook.
from src.ingestion import extract
from src.transform import silver, gold

# COMMAND ----------
raw = spark.createDataFrame(extract())
raw.write.format("delta").mode("append").saveAsTable("fx_bronze")
clean = silver(spark.table("fx_bronze"))
clean.write.format("delta").mode("overwrite").saveAsTable("fx_silver")
gold(clean).write.format("delta").mode("overwrite").saveAsTable("fx_gold")
display(spark.table("fx_gold"))
