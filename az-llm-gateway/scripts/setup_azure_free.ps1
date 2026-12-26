param(
    [string]$Location = "eastus2",
    [string]$ResourceGroup = "rg-azsuite-free",
    [string]$Suffix = "rs04",
    [string]$LogAnalyticsName = "law-azsuite-free",
    [string]$AppInsightsName = "appi-azsuite-free",
    [string]$UamiName = "uami-llm-gateway",
    [string]$ContentSafetyName = "cs-azsuite-free",
    [string]$AcaEnvName = "cae-azsuite-free"
)

$ErrorActionPreference = "Stop"

$KeyVaultName = "kv-azsuite-$Suffix"
$ContentSafetyDomain = "cs-azsuite-free-$Suffix"

Write-Host "=== F1 Phase D: Provision Free-Tier Foundations ===" -ForegroundColor Cyan
Write-Host "Location      : $Location"
Write-Host "ResourceGroup : $ResourceGroup"
Write-Host "KeyVault      : $KeyVaultName"
Write-Host "ContentSafety : $ContentSafetyName (custom domain: $ContentSafetyDomain)"
Write-Host ""

# 1. Verify active subscription
$sub = az account show --query "{name:name, id:id, state:state}" -o json | ConvertFrom-Json
if (-not $sub.id) { throw "No active Azure subscription. Run 'az login' first." }
Write-Host "[1/9] Active subscription: $($sub.name) ($($sub.id))"

# 2. Ensure required resource providers are registered
Write-Host "[2/9] Verifying required Azure Resource Providers..."
$requiredProviders = @(
    "Microsoft.App",
    "Microsoft.KeyVault",
    "Microsoft.CognitiveServices",
    "Microsoft.OperationalInsights",
    "Microsoft.Insights",
    "Microsoft.ManagedIdentity"
)
foreach ($ns in $requiredProviders) {
    $state = az provider show --namespace $ns --query "registrationState" -o tsv
    if ($state -ne "Registered") {
        Write-Host "  Registering $ns (current state: $state)..."
        az provider register --namespace $ns --only-show-errors | Out-Null
    }
}
$maxWait = 180
$waited = 0
while ($waited -lt $maxWait) {
    $pending = @()
    foreach ($ns in $requiredProviders) {
        $st = az provider show --namespace $ns --query "registrationState" -o tsv
        if ($st -ne "Registered") { $pending += "$ns=$st" }
    }
    if ($pending.Count -eq 0) { break }
    Write-Host "  Waiting for providers ($waited s): $($pending -join ', ')"
    Start-Sleep -Seconds 10
    $waited += 10
}
if ($pending.Count -gt 0) {
    throw "Timed out waiting for resource providers: $($pending -join ', ')"
}
Write-Host "  All 6 F1 resource providers are Registered."

# 3. Resource Group
Write-Host "[3/9] Creating Resource Group '$ResourceGroup' in '$Location'..."
az group create `
    --name $ResourceGroup `
    --location $Location `
    --tags track=free project=f1-az-llm-gateway managedBy=cli `
    --only-show-errors `
    --query "{name:name, location:location, state:properties.provisioningState}" -o table

# 4. Log Analytics Workspace with HARD 0.1 GB/day daily cap & 30-day retention
Write-Host "[4/9] Creating Log Analytics Workspace '$LogAnalyticsName' (daily cap = 0.1 GB/day)..."
az monitor log-analytics workspace create `
    --resource-group $ResourceGroup `
    --workspace-name $LogAnalyticsName `
    --location $Location `
    --sku PerGB2018 `
    --quota 0.1 `
    --retention-time 30 `
    --tags track=free project=f1-az-llm-gateway `
    --only-show-errors `
    --query "{name:name, dailyQuotaGb:workspaceCapping.dailyQuotaGb, retentionInDays:retentionInDays}" -o table

$lawArmId = az monitor log-analytics workspace show `
    --resource-group $ResourceGroup `
    --workspace-name $LogAnalyticsName `
    --query "id" -o tsv
$lawCustomerId = az monitor log-analytics workspace show `
    --resource-group $ResourceGroup `
    --workspace-name $LogAnalyticsName `
    --query "customerId" -o tsv
$lawSharedKey = az monitor log-analytics workspace get-shared-keys `
    --resource-group $ResourceGroup `
    --workspace-name $LogAnalyticsName `
    --query "primarySharedKey" -o tsv

# 5. Workspace-based Application Insights
Write-Host "[5/9] Creating Application Insights '$AppInsightsName' linked to '$LogAnalyticsName'..."
az monitor app-insights component create `
    --app $AppInsightsName `
    --location $Location `
    --resource-group $ResourceGroup `
    --workspace $lawArmId `
    --application-type web `
    --kind web `
    --tags track=free project=f1-az-llm-gateway `
    --only-show-errors `
    --query "{name:name, appId:appId, provisioningState:provisioningState}" -o table

$appInsightsConn = az monitor app-insights component show `
    --app $AppInsightsName `
    --resource-group $ResourceGroup `
    --query "connectionString" -o tsv

# 6. User-Assigned Managed Identity
Write-Host "[6/9] Creating User-Assigned Managed Identity '$UamiName'..."
$uami = az identity create `
    --name $UamiName `
    --resource-group $ResourceGroup `
    --location $Location `
    --tags track=free project=f1-az-llm-gateway `
    --only-show-errors | ConvertFrom-Json
Write-Host "  UAMI clientId   : $($uami.clientId)"
Write-Host "  UAMI principalId: $($uami.principalId)"

# Helper: run an Azure existence probe without triggering PS 5.1 NativeCommandError
function Test-AzExists {
    param([scriptblock]$Probe)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $out = & $Probe 2>$null
        return ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace(($out -join "")))
    } finally {
        $ErrorActionPreference = $prev
    }
}

# 7. Azure Key Vault (RBAC-only) + Least-Privilege Role Assignments + Seed Secrets
Write-Host "[7/9] Creating Key Vault '$KeyVaultName' (RBAC authorization enabled)..."
if (-not (Test-AzExists { az keyvault show --name $KeyVaultName --resource-group $ResourceGroup --query "id" -o tsv })) {
    az keyvault create `
        --name $KeyVaultName `
        --resource-group $ResourceGroup `
        --location $Location `
        --sku standard `
        --enable-rbac-authorization true `
        --retention-days 7 `
        --tags track=free project=f1-az-llm-gateway `
        --only-show-errors `
        --query "{name:name, vaultUri:properties.vaultUri, rbac:properties.enableRbacAuthorization}" -o table
} else {
    Write-Host "  Key Vault '$KeyVaultName' already exists."
}
$kvId = az keyvault show --name $KeyVaultName --resource-group $ResourceGroup --query "id" -o tsv
$myObjectId = az ad signed-in-user show --query "id" -o tsv

Write-Host "  Assigning RBAC roles on Key Vault..."
az role assignment create `
    --assignee-object-id $uami.principalId `
    --assignee-principal-type ServicePrincipal `
    --role "Key Vault Secrets User" `
    --scope $kvId `
    --only-show-errors | Out-Null

az role assignment create `
    --assignee-object-id $myObjectId `
    --assignee-principal-type User `
    --role "Key Vault Secrets Officer" `
    --scope $kvId `
    --only-show-errors | Out-Null

Write-Host "  Seeding secrets into Key Vault (retrying briefly for RBAC propagation)..."
$seeded = $false
for ($attempt = 1; $attempt -le 8; $attempt++) {
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    az keyvault secret set --vault-name $KeyVaultName --name "appinsights-conn" --value $appInsightsConn --only-show-errors 2>$null | Out-Null
    $setOk = ($LASTEXITCODE -eq 0)
    $ErrorActionPreference = $prevPref
    if ($setOk) {
        if (-not (Test-AzExists { az keyvault secret show --vault-name $KeyVaultName --name "gateway-api-key" --query "id" -o tsv })) {
            $bytes = New-Object byte[] 24
            [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
            $gwKey = "azgw_" + ([Convert]::ToBase64String($bytes) -replace '[^a-zA-Z0-9]', '')
            az keyvault secret set --vault-name $KeyVaultName --name "gateway-api-key" --value $gwKey --only-show-errors | Out-Null
            Write-Host "  Generated and stored 'gateway-api-key' in Key Vault (value hidden)."
        } else {
            Write-Host "  'gateway-api-key' already exists in Key Vault (preserved)."
        }
        Write-Host "  Stored 'appinsights-conn' in Key Vault."
        $seeded = $true
        break
    } else {
        Write-Host "  RBAC propagation wait (attempt $attempt/8)..."
        Start-Sleep -Seconds 10
    }
}
if (-not $seeded) {
    Write-Warning "Key Vault RBAC is still propagating; run 'az keyvault secret set' for appinsights-conn and gateway-api-key in a minute."
}

# 8. Azure AI Content Safety (F0 Free Tier + Custom Domain for Keyless Entra ID)
Write-Host "[8/9] Creating Azure AI Content Safety '$ContentSafetyName' (SKU F0 Free)..."
if (-not (Test-AzExists { az cognitiveservices account show --name $ContentSafetyName --resource-group $ResourceGroup --query "id" -o tsv })) {
    az cognitiveservices account create `
        --name $ContentSafetyName `
        --resource-group $ResourceGroup `
        --location $Location `
        --kind ContentSafety `
        --sku F0 `
        --custom-domain $ContentSafetyDomain `
        --yes `
        --tags track=free project=f1-az-llm-gateway `
        --only-show-errors `
        --query "{name:name, sku:sku.name, endpoint:properties.endpoint}" -o table
} else {
    Write-Host "  Content Safety '$ContentSafetyName' already exists."
}
$csId = az cognitiveservices account show --name $ContentSafetyName --resource-group $ResourceGroup --query "id" -o tsv
$csEndpoint = az cognitiveservices account show --name $ContentSafetyName --resource-group $ResourceGroup --query "properties.endpoint" -o tsv

Write-Host "  Granting 'Cognitive Services User' to '$UamiName' on '$ContentSafetyName'..."
az role assignment create `
    --assignee-object-id $uami.principalId `
    --assignee-principal-type ServicePrincipal `
    --role "Cognitive Services User" `
    --scope $csId `
    --only-show-errors | Out-Null

# 9. Azure Container Apps Environment (Consumption plan, linked to capped Log Analytics)
Write-Host "[9/9] Creating Container Apps Environment '$AcaEnvName' (Consumption)..."
if (-not (Test-AzExists { az containerapp env show --name $AcaEnvName --resource-group $ResourceGroup --query "id" -o tsv })) {
    az containerapp env create `
        --name $AcaEnvName `
        --resource-group $ResourceGroup `
        --location $Location `
        --logs-destination log-analytics `
        --logs-workspace-id $lawCustomerId `
        --logs-workspace-key $lawSharedKey `
        --tags track=free project=f1-az-llm-gateway `
        --only-show-errors `
        --query "{name:name, defaultDomain:properties.defaultDomain, state:properties.provisioningState}" -o table
} else {
    Write-Host "  Container Apps Environment '$AcaEnvName' already exists."
}

Write-Host "`n=== Phase D Provisioning Complete ===" -ForegroundColor Green
Write-Host "Resource Group          : $ResourceGroup ($Location)"
Write-Host "Log Analytics           : $LogAnalyticsName (dailyQuotaGb = 0.1)"
Write-Host "Application Insights    : $AppInsightsName"
Write-Host "Managed Identity (UAMI) : $UamiName (clientId=$($uami.clientId))"
Write-Host "Key Vault               : $KeyVaultName (RBAC-only)"
Write-Host "Content Safety (F0)     : $ContentSafetyName ($csEndpoint)"
Write-Host "ACA Environment         : $AcaEnvName (Consumption)"
Write-Host "`nNext: Store 'github-models-token' in Key Vault if using GitHub Models, then run Phase B (GHCR) & Phase E (deploy_aca.ps1)."
