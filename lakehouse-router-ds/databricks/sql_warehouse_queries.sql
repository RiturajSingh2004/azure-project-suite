-- Databricks Free Edition 2X-Small SQL Warehouse FinOps & Router Monitoring Queries

-- 1. Cost & Latency Comparison by Route & Model
SELECT
    route,
    model,
    COUNT(*) AS requests,
    ROUND(AVG(latency_ms), 1) AS avg_latency_ms,
    ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY latency_ms), 1) AS p95_latency_ms,
    ROUND(SUM(cost_estimate_usd), 6) AS total_spend_usd,
    ROUND(1000.0 * AVG(cost_estimate_usd), 4) AS usd_per_1k_requests
FROM workspace.azsuite_f5.silver_gateway_events_clean
GROUP BY route, model
ORDER BY total_spend_usd DESC;

-- 2. Prompt Cacheability Opportunity by Dataset
SELECT
    dataset_tag,
    total_events,
    unique_prompts,
    cacheable_repeat_pct,
    total_cost_usd,
    ROUND(total_cost_usd * (cacheable_repeat_pct / 100.0), 6) AS estimated_cache_savings_usd
FROM workspace.azsuite_f5.gold_route_finops_summary
ORDER BY estimated_cache_savings_usd DESC;
