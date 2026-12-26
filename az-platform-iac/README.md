# F6: `az-platform-iac` — Modular Bicep IaC, GitHub OIDC (`what-if`), Azure Policy Guardrails & Read-Only Ops Agent

Codifies the entire **F1–F3 Free-Track cloud infrastructure** in modular **Bicep**, validates it live via **`az deployment group what-if`**, wires passwordless **GitHub Actions OIDC** (`what-if` on PRs + weekly drift checks), defines **Azure Policy** free-tier/security guardrails, documents JIT elevation in **ADR-001 (Entra PIM vs. OIDC Approval Gate)**, and runs a strictly **Read-Only Ops & Compliance Auditor** against live `rg-azsuite-free`.

## Key Verification Results
- **Modular Bicep (`Bicep CLI v0.50.24`):** [main.bicep](infra/main.bicep) (5 modules: `observability`, `security_identity`, `aca_environment`, `sql_free`, `rag_free`) + [free_track_guardrails.bicep](infra/policies/free_track_guardrails.bicep) -> **`az bicep build` & `az bicep lint` passed with 0 errors / 0 warnings**.
- **Live ARM Preview (`az deployment group what-if` on `rg-azsuite-free`):** **`status: Succeeded`**, **0 destructive deletes**, validating idempotent declarative modeling of all live Free-Track services.
- **Live Read-Only Ops & Drift Audit ([live_ops_audit_report.md](docs/live_ops_audit_report.md)):** Verified **8/8 Free-Track & Security Controls PASS** live on `rg-azsuite-free` (Log Analytics `0.1 GB/day`, Key Vault RBAC-only, Azure SQL Free `AutoPause`, AI Search `free`, Cosmos DB Free `400 RU/s`, Storage TLS 1.2 private blobs, ACA `minReplicas=0`, and zero Paid-Track leakage), plus captured inherited management-group policies (`sys.mfa-delete`, `sys.blockwesteurope`).
- **Zero-Secret OIDC CI/CD:** [.github/workflows/f6-bicep-whatif-drift.yml](../.github/workflows/f6-bicep-whatif-drift.yml) + [setup_github_oidc.ps1](scripts/setup_github_oidc.ps1) + [ADR-001](docs/adr-001-entra-pim-vs-oidc-approval.md).
- **CI Checks:** `uv run ruff check .` clean · `uv run pytest -v` (**10/10 passed** — verifying 8 forbidden mutation patterns hard-blocked + drift detection).

## System Architecture & OIDC Sequence Diagrams

Generated via [scripts/generate_diagrams.py](scripts/generate_diagrams.py) (300-DPI PNG + SVG + Interactive HTML):

- **Style 2 — Cloud Icon Clusters:** [PNG](docs/diagrams/f6_cloud_icon_clusters.png) · [SVG](docs/diagrams/f6_cloud_icon_clusters.svg) · [Interactive HTML](docs/diagrams/f6_cloud_icon_clusters.html)
- **Style 3 — ByteByteGo Illustrated Flow:** [PNG](docs/diagrams/f6_bytebytego_flow.png) · [SVG](docs/diagrams/f6_bytebytego_flow.svg) · [Interactive HTML](docs/diagrams/f6_bytebytego_flow.html)
- **Style 5 — GitHub OIDC, what-if & Read-Only Ops Sequence:** [PNG](docs/diagrams/f6_oidc_whatif_sequence.png) · [SVG](docs/diagrams/f6_oidc_whatif_sequence.svg)

![F6 Cloud Icon Clusters](docs/diagrams/f6_cloud_icon_clusters.png)

![F6 ByteByteGo Illustrated Flow](docs/diagrams/f6_bytebytego_flow.png)

![F6 OIDC & What-If Sequence](docs/diagrams/f6_oidc_whatif_sequence.png)
