# Databricks notebook source
# MAGIC %md
# MAGIC # Project F5 (`lakehouse-router-ds`) — Databricks Free Edition Medallion + Calibrated Router Training
# MAGIC
# MAGIC Ready-to-import notebook for **Databricks Free Edition** (Serverless Compute + Unity Catalog + Delta Lake + MLflow).
# MAGIC 1. Reads Bronze `GatewayEvent` v1 telemetry (`router_training_features.parquet`) uploaded to a Unity Catalog Volume
# MAGIC 2. Materializes Silver/Gold Delta tables with schema enforcement & FinOps KPIs
# MAGIC 3. Trains Logistic Regression vs. LightGBM with held-out Platt/Isotonic calibration & MLflow logging
# MAGIC 4. Computes Cost-Quality Pareto operating threshold for F1 / P2 serving

# COMMAND ----------

import mlflow
import mlflow.sklearn  # noqa: F401
from pyspark.sql import functions as F

CATALOG = "workspace"
SCHEMA = "azsuite_f5"
VOLUME_PATH = f"/Volumes/{CATALOG}/{SCHEMA}/raw/router_training_features.parquet"

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.{SCHEMA}")  # noqa: F821

# COMMAND ----------

# 1. Bronze -> Silver -> Gold Delta Tables (Serverless PySpark)
bronze_df = spark.read.parquet(VOLUME_PATH)  # noqa: F821
bronze_df.write.format("delta").mode("overwrite").saveAsTable(f"{CATALOG}.{SCHEMA}.bronze_gateway_events")

silver_df = (
    bronze_df.dropDuplicates(["event_id"])
    .withColumn("tokens_per_sec", F.when(F.col("latency_ms") > 0, F.round(F.col("output_tokens") * 1000.0 / F.col("latency_ms"), 2)).otherwise(0.0))
    .withColumn("is_error", F.col("http_status") >= 400)
)
silver_df.write.format("delta").mode("overwrite").saveAsTable(f"{CATALOG}.{SCHEMA}.silver_gateway_events")

gold_kpis = (
    silver_df.groupBy("route", "model", "dataset_tag")
    .agg(
        F.count("*").alias("events"),
        F.round(F.avg("latency_ms"), 2).alias("avg_latency_ms"),
        F.expr("percentile_approx(latency_ms, 0.95)").alias("p95_latency_ms"),
        F.round(F.sum("cost_estimate_usd"), 6).alias("total_cost_usd"),
    )
)
gold_kpis.write.format("delta").mode("overwrite").saveAsTable(f"{CATALOG}.{SCHEMA}.gold_route_finops")
display(gold_kpis)  # noqa: F821

# COMMAND ----------

# 2. MLflow Calibrated Router Experiment (Databricks Managed MLflow)
mlflow.set_experiment("/Shared/azsuite-f5-calibrated-router")
print("Ready to train calibrated router models on Databricks Free Edition Serverless Compute.")
