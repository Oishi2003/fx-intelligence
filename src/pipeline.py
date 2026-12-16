import os
from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable
from pyspark.sql import SparkSession
from src.ingestion import extract
from src.transform import silver, gold
from src.warehouse import load

def run():
    builder = (SparkSession.builder.master("local[2]").appName("FX Intelligence")
        .config("spark.sql.extensions","io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog","org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.shuffle.partitions","4"))
    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    root = os.getenv("DATA_DIR","data")
    try:
        records = extract()
        if not records:
            raise ValueError("API returned no records")
        raw = spark.createDataFrame(records)
        raw.write.format("delta").mode("append").save(root+"/bronze")
        clean = silver(raw)
        path = root+"/silver"
        if DeltaTable.isDeltaTable(spark,path):
            (DeltaTable.forPath(spark,path).alias("t").merge(clean.alias("s"),
                "t.day=s.day AND t.base=s.base AND t.currency=s.currency")
                .whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())
        else:
            clean.write.format("delta").save(path)
        result = gold(spark.read.format("delta").load(path))
        result.write.format("delta").mode("overwrite").save(root+"/gold")
        load(result.collect())
        print({"input":len(records),"valid":clean.count(),"warehouse_rows":result.count()})
    finally:
        spark.stop()

if __name__ == "__main__":
    run()
