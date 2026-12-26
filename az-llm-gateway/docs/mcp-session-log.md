# F1 Azure MCP Session Log

Track every prompt given to `@azure/mcp` and `microsoft-learn` MCP, which tool ran, what you verified, and any operational quirks discovered (parallel to `gcp-llm-api/docs/mcp-session-log.md`).

| Date | MCP Server | Prompt / Goal | Tool Called | Key Finding / Lesson |
|---|---|---|---|---|
| 2026-12-26 | `azure` | Verify active subscription via MCP | `subscription_list` | Connected cleanly via `az login` (`AzureCliCredential`). Active default subscription: `Azure subscription 1` (`fd001dfd-4d41-4c8f-8339-db0fe8e21bc0`), state `Enabled`. |
| 2026-12-26 | `azure` | Audit existing resource groups | `group_list` | Clean slate (`groups: []`); zero existing resources. |
| 2026-12-26 | `microsoft-learn` | Verify single Azure region supporting F1–F6 free tiers | `microsoft_docs_search` | Eliminated `centralindia` (no Content Safety `F0`) and `southeastasia` (no Content Harms Text); locked **`eastus2`** for full Content Safety `F0`, ACA Consumption, Key Vault, Azure SQL Free, Cosmos DB Free, and AI Search Free. |
| 2026-12-26 | `microsoft-learn` | Confirm CLI flags for keyless Content Safety, LAW daily cap, and ACA Key Vault refs | `microsoft_docs_search` | Verified `--custom-domain` is required for Entra/MI auth on Content Safety, `--quota 0.1` sets the `0.1 GB/day` Log Analytics cap, and ACA secret names must be `<= 20` chars (`gh-models-token`, `gateway-api-key`, `appinsights-conn`). |
| 2026-12-26 | `azure` | Verify Phase D resource group, RBAC, and Key Vault secrets | `group_list`, `role` (`role_assignment_list`), `keyvault` (`keyvault_secret_get`), `monitor` (`monitor_workspace_list`) | Confirmed `rg-azsuite-free` (`eastus2`), `law-azsuite-free` (`customerId: acdf8d43-eaff-49b4-8c78-3c0cfcfa9c51`), exact 3 least-privilege RBAC role assignments (`Key Vault Secrets User` + `Cognitive Services User` on `uami-llm-gateway`, `Key Vault Secrets Officer` on operator), and `["appinsights-conn", "gateway-api-key"]` present in `kv-azsuite-rs04` (values never exposed). |
