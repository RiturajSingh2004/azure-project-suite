# Project F6 (`az-platform-iac`) — Live Read-Only Ops & Compliance Audit Report

**Resource Group:** `rg-azsuite-free` · **Audited At:** `2026-12-26T06:20:34.993711+00:00` · **Total Resources:** `12` · **Score:** **`8/8 PASS`** (`0` failed)

## 1. Free-Track Guardrail & Security Control Matrix

| Control | Guardrail | Resource | Status | Observed Live State | Policy Target |
|---|---|---|---|---|---|
| `FREE-01` | Log Analytics Daily Ingestion Cap | `law-azsuite-free` | **PASS** | `dailyQuotaGb=0.1` | `0 < dailyQuotaGb <= 0.1` |
| `SEC-01` | Key Vault RBAC-Only Authorization | `kv-azsuite-rs04` | **PASS** | `enableRbacAuthorization=True` | `enableRbacAuthorization=True` |
| `FREE-02` | Azure SQL Always-Free AutoPause Cap | `sqldb-azsuite-analyst` | **PASS** | `useFreeLimit=True, exhaustionBehavior=AutoPause` | `useFreeLimit=True, exhaustionBehavior=AutoPause` |
| `FREE-03` | Azure AI Search Free SKU Guardrail | `srch-azsuite-rs04` | **PASS** | `sku=free` | `sku=free (50 MB cap)` |
| `FREE-04` | Cosmos DB Free Tier & <=1,000 RU/s Cap | `cosmos-azsuite-rs04` | **PASS** | `enableFreeTier=True, containerThroughput=400 RU/s` | `enableFreeTier=True, throughput<=1000 RU/s` |
| `SEC-02` | Storage TLS 1.2 & Private Blob Access | `stazsuiters04` | **PASS** | `minimumTlsVersion=TLS1_2, allowBlobPublicAccess=False` | `minimumTlsVersion=TLS1_2, allowBlobPublicAccess=False` |
| `FREE-05` | Container Apps Scale-to-Zero Guardrail | `rg-azsuite-free` | **PASS** | `0 active Container Apps (zero idle compute)` | `minReplicas=0, maxReplicas<=2 (or 0 apps)` |
| `ISO-01` | Free/Paid Track Resource Group Isolation | `rg-azsuite-free` | **PASS** | `0 paid-track resource types` | `Zero ACR/AKS/Databricks/EventHubs in rg-azsuite-free` |

## 2. Live Inherited Management-Group Policies

- `(none returned)`
