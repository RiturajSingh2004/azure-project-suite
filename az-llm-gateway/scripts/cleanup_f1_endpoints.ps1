param(
    [string]$ResourceGroup = "rg-azsuite-free",
    [string]$AppName = "az-llm-gateway",
    [string]$ContentSafetyName = "cs-azsuite-free"
)

$ErrorActionPreference = "Stop"

Write-Host "=== F1 Cleanup: Removing active F1 endpoints while keeping `$0 idle shared foundations ===" -ForegroundColor Cyan

$prev = $ErrorActionPreference
$ErrorActionPreference = "Continue"
az containerapp show --name $AppName --resource-group $ResourceGroup --query "id" -o tsv 2>$null | Out-Null
$hasApp = ($LASTEXITCODE -eq 0)
az cognitiveservices account show --name $ContentSafetyName --resource-group $ResourceGroup --query "id" -o tsv 2>$null | Out-Null
$hasCs = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = $prev

if ($hasApp) {
    Write-Host "Deleting Container App '$AppName'..."
    az containerapp delete --name $AppName --resource-group $ResourceGroup --yes --only-show-errors
} else {
    Write-Host "Container App '$AppName' already removed."
}

if ($hasCs) {
    Write-Host "Deleting Content Safety '$ContentSafetyName'..."
    az cognitiveservices account delete --name $ContentSafetyName --resource-group $ResourceGroup --yes --only-show-errors
} else {
    Write-Host "Content Safety '$ContentSafetyName' already removed."
}

Write-Host "`n=== Remaining `$0 Idle Shared Foundations in $ResourceGroup ===" -ForegroundColor Green
& "$PSScriptRoot\audit_azure_resources.ps1" -ResourceGroup $ResourceGroup
