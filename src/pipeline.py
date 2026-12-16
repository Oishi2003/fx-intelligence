import os
from datetime import date, timedelta
from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable
from pyspark.sql import SparkSession
from src.ingestion import extract
from src.transform import silver, gold
from src.warehouse import load, start_audit, last_watermark, finish_audit

def run():
    run_id = start_audit()
    start = end = None
    source = valid = loaded = None
    spark = None
    try:
        watermark = last_watermark()
        end = date.today()
        start = min(end, watermark - timedelta(days=7)) if watermark else end - timedelta(days=90)
        builder = (SparkSession.builder.master("local[2]").appName("FX Intelligence")
        .config("spark.sql.extensions","io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog","org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.shuffle.partitions","4"))
        spark = configure_spark_with_delta_pip(builder).getOrCreate()
        root = os.getenv("DATA_DIR","data")
        records = extract(start.isoformat(), end.isoformat())
        source = len(records)
        if not records:
            raise ValueError("API returned no records")
        raw = spark.createDataFrame(records)
        raw.write.format("delta").mode("append").save(root+"/bronze")
        clean = silver(raw)
        valid = clean.count()
        if not valid:
            raise ValueError("No valid records")
        path = root+"/silver"
        if DeltaTable.isDeltaTable(spark,path):
            (DeltaTable.forPath(spark,path).alias("t").merge(clean.alias("s"),
                "t.day=s.day AND t.base=s.base AND t.currency=s.currency")
                .whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())
        else:
            clean.write.format("delta").save(path)
        result = gold(spark.read.format("delta").load(path))
        result.write.format("delta").mode("overwrite").save(root+"/gold")
        rows = result.collect()
        load(rows)
        loaded = len(rows)
        latest = max(r.day for r in rows)
        finish_audit(run_id, start, end, source, valid, loaded, "SUCCESS", watermark=latest)
        print({"run_id":run_id,"input":source,"valid":valid,"warehouse_rows":loaded})
    except Exception as exc:
        finish_audit(run_id, start, end, source, valid, loaded, "FAILED", str(exc)[:2000])
        raise
    finally:
        if spark is not None:
            spark.stop()

if __name__ == "__main__":
    run()
