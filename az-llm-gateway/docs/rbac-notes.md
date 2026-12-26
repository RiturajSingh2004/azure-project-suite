# F1 Entra RBAC & Least-Privilege Notes

Every identity and role assignment created for `az-llm-gateway` in `rg-azsuite-free` (`eastus2`), verified via `@azure/mcp` (`role` → `role_assignment_list`):

| Principal | Principal ID | Type | Role (Built-in GUID) | Scope | Why Required |
|---|---|---|---|---|---|
| `uami-llm-gateway` (`clientId`: `b69d7aeb-10cc-4aaa-b124-e6cd662c1d84`) | `9b6542a5-a38d-4425-84d4-eab78d9cfe59` | User-Assigned Managed Identity (`ServicePrincipal`) | `Key Vault Secrets User` (`4633458b-17de-408a-b874-0445c86b69e6`) | `kv-azsuite-rs04` | Allows Container App to resolve Key Vault secret references without static credentials or write access to secrets |
| `uami-llm-gateway` | `9b6542a5-a38d-4425-84d4-eab78d9cfe59` | User-Assigned Managed Identity (`ServicePrincipal`) | `Cognitive Services User` (`a97b65f3-24c7-4388-baec-2e87135dc908`) | `cs-azsuite-free` | Allows keyless Entra `DefaultAzureCredential` (`AZURE_CLIENT_ID`) calls to Azure AI Content Safety (`F0`) via custom domain `cs-azsuite-free-rs04.cognitiveservices.azure.com` |
| Signed-in Operator (Subscription Owner) | `8de2c612-436c-4dd8-9b73-a5d271177055` | `User` | `Key Vault Secrets Officer` (`b86a8fe4-44ce-4948-aee5-eccb2c155cd7`) | `kv-azsuite-rs04` | Allows operator to seed/rotate secrets (`appinsights-conn`, `gateway-api-key`, `github-models-token`) under RBAC-only Key Vault (no legacy Vault Access Policies) |
