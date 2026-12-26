-- Production Apache Flink SQL (1.20+) definition for Project F4 (streamlab)
-- and P1 (Azure Event Hubs Standard Kafka Endpoint).
-- Demonstrates:
--   1. Event-time watermark (30-second bounded out-of-orderness)
--   2. 1-minute Tumbling Window KPI aggregation per (route, model)
--   3. 5-minute Sliding (HOP) Window SLO breach alerting

CREATE TABLE gateway_events_kafka (
    schema_version    STRING,
    event_id          STRING,
    timestamp_utc     STRING,
    event_ts          AS TO_TIMESTAMP_LTZ(
                          UNIX_TIMESTAMP(SUBSTRING(timestamp_utc, 1, 19), 'yyyy-MM-dd''T''HH:mm:ss') * 1000,
                          3
                      ),
    request_id        STRING,
    route             STRING,
    provider          STRING,
    model             STRING,
    fallback_used     BOOLEAN,
    stream            BOOLEAN,
    prompt_chars      INT,
    prompt_sha256     STRING,
    input_tokens      INT,
    output_tokens     INT,
    latency_ms        INT,
    ttft_ms           INT,
    tpot_ms           DOUBLE,
    cost_estimate_usd DOUBLE,
    safety_verdict    STRING,
    outcome           STRING,
    http_status       INT,
    dataset_tag       STRING,
    WATERMARK FOR event_ts AS event_ts - INTERVAL '30' SECOND
) WITH (
    'connector' = 'kafka',
    'topic' = 'gateway.events.v1',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'properties.group.id' = 'flink-gateway-kpis-v1',
    'scan.startup.mode' = 'earliest-offset',
    'format' = 'json',
    'json.ignore-parse-errors' = 'false'
);

CREATE TABLE route_minute_kpis_sink (
    window_start       TIMESTAMP(3),
    window_end         TIMESTAMP(3),
    route              STRING,
    model              STRING,
    event_count        BIGINT,
    avg_latency_ms     DOUBLE,
    max_latency_ms     INT,
    avg_ttft_ms        DOUBLE,
    total_cost_usd     DOUBLE,
    error_count        BIGINT,
    rate_limited_count BIGINT
) WITH (
    'connector' = 'kafka',
    'topic' = 'gateway.kpis.1m',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'format' = 'json'
);

-- 1-Minute Tumbling Window Aggregation
INSERT INTO route_minute_kpis_sink
SELECT
    window_start,
    window_end,
    route,
    model,
    COUNT(*)                                                     AS event_count,
    ROUND(AVG(CAST(latency_ms AS DOUBLE)), 2)                    AS avg_latency_ms,
    MAX(latency_ms)                                              AS max_latency_ms,
    ROUND(AVG(CAST(ttft_ms AS DOUBLE)), 2)                       AS avg_ttft_ms,
    ROUND(SUM(cost_estimate_usd), 6)                             AS total_cost_usd,
    SUM(CASE WHEN http_status >= 400 THEN 1 ELSE 0 END)          AS error_count,
    SUM(CASE WHEN outcome = 'rate_limited' THEN 1 ELSE 0 END)    AS rate_limited_count
FROM TABLE(
    TUMBLE(TABLE gateway_events_kafka, DESCRIPTOR(event_ts), INTERVAL '1' MINUTE)
)
GROUP BY window_start, window_end, route, model;
