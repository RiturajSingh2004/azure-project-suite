-- Databricks Free Edition Lakeflow Declarative Pipelines (Delta Live Tables) SQL
-- Materializes Bronze -> Silver -> Gold medallion tables over F1/F4 GatewayEvent v1 spine.

CREATE OR REFRESH STREAMING TABLE bronze_gateway_events
COMMENT "Raw GatewayEvent v1 JSONL/Parquet ingested from cloud storage / UC Volume"
AS SELECT *
FROM STREAM read_files(
    '/Volumes/workspace/azsuite_f5/raw/',
    format => 'parquet'
);

CREATE OR REFRESH MATERIALIZED VIEW silver_gateway_events_clean (
    CONSTRAINT valid_route EXPECT (route IN ('fast', 'strong')) ON VIOLATION DROP ROW,
    CONSTRAINT non_negative_cost EXPECT (cost_estimate_usd >= 0.0) ON VIOLATION DROP ROW
)
COMMENT "Deduplicated GatewayEvent v1 telemetry with derived TPS and SLO breach flags"
AS
WITH ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY event_id ORDER BY timestamp_utc ASC) AS rn
    FROM LIVE.bronze_gateway_events
)
SELECT
    event_id,
    timestamp_utc,
    route,
    model,
    prompt_chars,
    prompt_sha256,
    input_tokens,
    output_tokens,
    latency_ms,
    ttft_ms,
    cost_estimate_usd,
    outcome,
    http_status,
    dataset_tag,
    CASE WHEN latency_ms > 0 THEN ROUND(output_tokens * 1000.0 / latency_ms, 2) ELSE 0.0 END AS tokens_per_sec,
    ((route = 'fast' AND ttft_ms > 180) OR (route = 'strong' AND ttft_ms > 450)) AS slo_ttft_breach
FROM ranked
WHERE rn = 1;

CREATE OR REFRESH MATERIALIZED VIEW gold_route_finops_summary
COMMENT "Gold FinOps & SLO rollup powering Databricks 2X-Small SQL Warehouse dashboards"
AS
SELECT
    dataset_tag,
    route,
    model,
    COUNT(*) AS total_events,
    COUNT(DISTINCT prompt_sha256) AS unique_prompts,
    ROUND(100.0 * (COUNT(*) - COUNT(DISTINCT prompt_sha256)) / COUNT(*), 2) AS cacheable_repeat_pct,
    ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY latency_ms), 2) AS p95_latency_ms,
    ROUND(SUM(cost_estimate_usd), 6) AS total_cost_usd,
    SUM(CASE WHEN slo_ttft_breach THEN 1 ELSE 0 END) AS ttft_slo_breaches
FROM LIVE.silver_gateway_events_clean
GROUP BY dataset_tag, route, model;
