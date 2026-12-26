param(
    [Parameter(Mandatory = $true)]
    [string]$Image,
    [string]$ResourceGroup = "rg-azsuite-free",
    [string]$AppName = "az-llm-gateway",
    [string]$AcaEnvName = "cae-azsuite-free",
    [string]$UamiName = "uami-llm-gateway",
    [string]$KeyVaultName = "kv-azsuite-rs04",
    [string]$ContentSafetyName = "cs-azsuite-free",
    [ValidateSet("mock", "github_models", "foundry")]
    [string]$LlmProvider = "github_models",
    [ValidateSet("off", "heuristic", "azure_content_safety")]
    [string]$SafetyMode = "azure_content_safety"
)

$ErrorActionPreference = "Stop"

Write-Host "=== F1 Phase E: Deploy '$AppName' to Azure Container Apps (Consumption) ===" -ForegroundColor Cyan

$uami = az identity show --name $UamiName --resource-group $ResourceGroup | ConvertFrom-Json
$kvUri = az keyvault show --name $KeyVaultName --resource-group $ResourceGroup --query "properties.vaultUri" -o tsv
$kvUri = $kvUri.TrimEnd("/")
$csEndpoint = az cognitiveservices account show --name $ContentSafetyName --resource-group $ResourceGroup --query "properties.endpoint" -o tsv

$secrets = @(
    "gateway-api-key=keyvaultref:$kvUri/secrets/gateway-api-key,identityref:$($uami.id)",
    "appinsights-conn=keyvaultref:$kvUri/secrets/appinsights-conn,identityref:$($uami.id)"
)

$envVars = @(
    "LLM_PROVIDER=$LlmProvider",
    "SAFETY_MODE=$SafetyMode",
    "CONTENT_SAFETY_ENDPOINT=$csEndpoint",
    "AZURE_CLIENT_ID=$($uami.clientId)",
    "GATEWAY_API_KEY=secretref:gateway-api-key",
    "APPLICATIONINSIGHTS_CONNECTION_STRING=secretref:appinsights-conn",
    "LOG_LEVEL=INFO"
)

if ($LlmProvider -eq "github_models") {
    $secrets += "gh-models-token=keyvaultref:$kvUri/secrets/github-models-token,identityref:$($uami.id)"
    $envVars += "GITHUB_MODELS_TOKEN=secretref:gh-models-token"
}

$prevPref = $ErrorActionPreference
$ErrorActionPreference = "Continue"
$existsOut = az containerapp show --name $AppName --resource-group $ResourceGroup --query "id" -o tsv 2>$null
$exists = ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace(($existsOut -join "")))
$ErrorActionPreference = $prevPref
if (-not $exists) {
    Write-Host "Creating Container App '$AppName' (minReplicas=0, maxReplicas=2, Consumption)..."
    az containerapp create `
        --name $AppName `
        --resource-group $ResourceGroup `
        --environment $AcaEnvName `
        --workload-profile-name Consumption `
        --image $Image `
        --target-port 8080 `
        --ingress external `
        --cpu 0.5 `
        --memory 1.0Gi `
        --min-replicas 0 `
        --max-replicas 2 `
        --user-assigned $uami.id `
        --secrets $secrets `
        --env-vars $envVars `
        --tags track=free project=f1-az-llm-gateway `
        --only-show-errors `
        --query "{name:name, fqdn:properties.configuration.ingress.fqdn, minReplicas:properties.template.scale.minReplicas, maxReplicas:properties.template.scale.maxReplicas}" -o table
} else {
    Write-Host "Updating existing Container App '$AppName'..."
    az containerapp secret set `
        --name $AppName `
        --resource-group $ResourceGroup `
        --secrets $secrets `
        --only-show-errors | Out-Null

    az containerapp update `
        --name $AppName `
        --resource-group $ResourceGroup `
        --image $Image `
        --min-replicas 0 `
        --max-replicas 2 `
        --set-env-vars $envVars `
        --only-show-errors `
        --query "{name:name, fqdn:properties.configuration.ingress.fqdn, latestRevision:properties.latestRevisionName}" -o table
}

$fqdn = az containerapp show --name $AppName --resource-group $ResourceGroup --query "properties.configuration.ingress.fqdn" -o tsv
Write-Host "`nLive URL: https://$fqdn" -ForegroundColor Green
Write-Host "Note: Configure HTTP liveness (/livez) and readiness (/readyz) probes via YAML/Bicep or verify directly with smoke_test.ps1."
