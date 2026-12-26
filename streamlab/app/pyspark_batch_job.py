"""
Reference PySpark 3.5/4.0 + Delta Lake batch job (for Docker 'batch' profile,
F5 Databricks Free Edition, and P1 Azure Databricks Auto Loader parity).
Reads Bronze GatewayEvent v1 JSONL/Parquet -> Silver deduplicated -> Gold 1m KPIs.
"""

from __future__ import annotations

import sys
from pathlib import Path


def run_pyspark_medallion(input_jsonl: str, output_root: str) -> None:
    from pyspark.sql import SparkSession, Window
    from pyspark.sql import functions as F

    spark = (
        SparkSession.builder.appName("azsuite-f4-streamlab-batch")
        .master("local[2]")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.driver.memory", "1g")
        .getOrCreate()
    )
    try:
        bronze = spark.read.json(input_jsonl).withColumn("event_ts", F.to_timestamp("timestamp_utc"))
        bronze.write.mode("overwrite").partitionBy("route").parquet(f"{output_root}/bronze_spark")

        w_dedup = Window.partitionBy("event_id").orderBy(F.col("event_ts").asc())
        silver = (
            bronze.withColumn("_rn", F.row_number().over(w_dedup))
            .filter(F.col("_rn") == 1)
            .drop("_rn")
            .withColumn("window_start", F.date_trunc("minute", F.col("event_ts")))
            .withColumn("is_error", F.col("http_status") >= 400)
        )
        silver.write.mode("overwrite").parquet(f"{output_root}/silver_spark")

        gold = silver.groupBy("window_start", "route", "model").agg(
            F.count("*").alias("event_count"),
            F.round(F.avg("latency_ms"), 2).alias("avg_latency_ms"),
            F.expr("percentile_approx(latency_ms, 0.95)").alias("p95_latency_ms"),
            F.round(F.sum("cost_estimate_usd"), 6).alias("total_cost_usd"),
            F.sum(F.when(F.col("is_error"), 1).otherwise(0)).alias("error_count"),
        )
        gold.write.mode("overwrite").parquet(f"{output_root}/gold_spark")
    finally:
        spark.stop()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python app/pyspark_batch_job.py <input_jsonl> <output_root>")
        sys.exit(1)
    run_pyspark_medallion(sys.argv[1], str(Path(sys.argv[2])))
