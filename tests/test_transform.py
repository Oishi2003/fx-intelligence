import pytest
from pyspark.sql import SparkSession
from src.transform import silver, gold

@pytest.fixture(scope="module")
def spark():
    s=SparkSession.builder.master("local[2]").appName("tests").config("spark.sql.shuffle.partitions","2").getOrCreate()
    yield s
    s.stop()

def test_clean_and_deduplicate(spark):
    raw=spark.createDataFrame([("2025-01-01","USD","INR",85.0),("2025-01-01","USD","INR",85.0),("2025-01-02","USD","INR",-1.0)],["day","base","currency","rate"])
    assert silver(raw).count()==1

def test_returns(spark):
    raw=spark.createDataFrame([("2025-01-01","USD","INR",100.0),("2025-01-02","USD","INR",110.0)],["day","base","currency","rate"])
    rows=gold(silver(raw)).orderBy("day").collect()
    assert rows[0].daily_return is None
    assert rows[1].daily_return==pytest.approx(0.1)
