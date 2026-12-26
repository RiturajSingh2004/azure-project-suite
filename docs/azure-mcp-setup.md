# Azure CLI & MCP Control-Plane Setup

This suite uses **two official Microsoft MCP servers** as the control plane so you learn real Azure services interactively while keeping every mutating operation inspectable and least-privileged:

1. **`azure`** — Official Microsoft Azure MCP Server (`@azure/mcp`, stdio via `npx`). Covers Container Apps, Key Vault, SQL, Cosmos DB, AI Search, Foundry, AKS, Monitor, RBAC, Bicep schemas, Pricing, and Resource Graph.
2. **`microsoft-learn`** — Official Microsoft Learn Docs MCP (`https://learn.microsoft.com/api/mcp`, Streamable HTTP, no auth). Pulls live Microsoft Learn docs and code samples.

---

## Step 1: Install Azure CLI (Windows)

`az` CLI provides the local credential chain (`DefaultAzureCredential` / `AzureCliCredential`) that `@azure/mcp` authenticates through—no static service principal secrets needed on your laptop.

Run in PowerShell:

```powershell
winget install --exact --id Microsoft.AzureCLI
```

Restart your terminal, verify installation, and sign in:

```powershell
az --version
az login
az account list --output table
```

Pin your working subscription explicitly (replace `<SUBSCRIPTION_ID>`):

```powershell
az account set --subscription "<SUBSCRIPTION_ID>"
az account show --query "{name:name, id:id, tenantId:tenantId}" -o table
```

*(Optional for Bicep later in F6)*:
```powershell
az bicep install
az bicep version
```

---

## Step 2: Configure Antigravity MCP Servers (`mcp_config.json`)

Open Antigravity's global MCP config file:
`C:\Users\Rituraj Singh\.gemini\config\mcp_config.json`

*(Or in Antigravity UI: **Software Engineering** layout → **Plugins** → **Installed** → **MCP Servers** → **Copy Config File Path**.)*

Merge these two entries inside `"mcpServers"` (keeping your existing `gcloud` and science entries intact):

```json
{
  "mcpServers": {
    "azure": {
      "command": "cmd",
      "args": [
        "/c",
        "npx",
        "-y",
        "@azure/mcp@latest",
        "server",
        "start",
        "--read-only",
        "--mode",
        "namespace",
        "--namespace", "subscription",
        "--namespace", "group",
        "--namespace", "role",
        "--namespace", "policy",
        "--namespace", "pricing",
        "--namespace", "quota",
        "--namespace", "bicepschema",
        "--namespace", "containerapps",
        "--namespace", "keyvault",
        "--namespace", "applicationinsights",
        "--namespace", "monitor",
        "--namespace", "storage",
        "--namespace", "sql",
        "--namespace", "cosmos",
        "--namespace", "search",
        "--namespace", "foundryextensions",
        "--namespace", "eventhubs",
        "--namespace", "aks",
        "--namespace", "acr"
      ]
    },
    "microsoft-learn": {
      "url": "https://learn.microsoft.com/api/mcp"
    }
  }
}
```

### Why `--read-only` and `--mode namespace`?
- **`--mode namespace`** keeps the tool list compact and focused instead of injecting all 500+ tools into every prompt.
- **`--read-only` by default** lets you safely inspect subscriptions, resource groups, Key Vault metadata, App Insights logs, pricing, and Bicep schemas without accidental mutations.
- When you are ready for **Phase E (MCP-assisted deployment)** or creating specific resources, remove `"--read-only"` temporarily (or add namespaces like `"aks"` when reaching P2), reload MCP servers, and put `"--read-only"` back once done.

---

## Step 3: Verify MCP Connectivity

After reloading MCP servers in Antigravity, ask the agent:

1. *"Using `azure` MCP, list my Azure subscriptions and resource groups."*
2. *"Using `azure` MCP pricing tools, check current Consumption pricing for Azure Container Apps in `eastus` / `centralindia`."*
3. *"Using `microsoft-learn` MCP, fetch the official docs for Azure Container Apps Managed Identity + Key Vault secret references."*

Record the exact prompts, tool calls, and lessons in `az-llm-gateway/docs/mcp-session-log.md` (mirroring your GCP Project 1 habit).

---

## Step 4: Budget Alert Guardrail (Do Before Deploying Anything)

Before creating any Azure resource:
1. Open **Azure Portal → Cost Management + Billing → Budgets**.
2. Create a monthly budget named `azsuite-free-guardrail` with a low amount (e.g., **\$5/month**) and alerts at **50%, 80%, 100%** (actual + forecasted).
3. Remember: **Azure budget alerts notify you; they do not automatically stop spending.** Real hard caps come from:
   - Azure SQL Free → *"Auto-pause database until next month"* when free vCore-s expire.
   - Log Analytics Workspace → **Daily cap = `0.1 GB/day`**.
   - Container Apps → `minReplicas: 0`, `maxReplicas: 2`, Consumption plan.
