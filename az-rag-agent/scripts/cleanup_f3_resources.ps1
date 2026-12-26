<#
.SYNOPSIS
  Optional cleanup script to delete Project F3 resources (srch-azsuite-rs04, cosmos-azsuite-rs04, stazsuiters04)
  while preserving shared $0 foundations (law-azsuite-free, appi-azsuite-free, uami-llm-gateway, kv-azsuite-rs04, cae-azsuite-free).
  Note: Requires MFA-backed `az login --tenant f6601def-9976-458d-a767-401f2e150063` for DELETE operations.
#>
param(
    [string]$ResourceGroup = "rg-azsuite-free",
    [string]$SearchService = "srch-azsuite-rs04",
    [string]$CosmosAccount = "cosmos-azsuite-rs04",
    [string]$StorageAccount = "stazsuiters04"
)

$ErrorActionPreference = "Stop"

Write-Host "Deleting F3 Azure AI Search ($SearchService)..." -ForegroundColor Yellow
az search service delete --name $SearchService --resource-group $ResourceGroup --yes --only-show-errors

Write-Host "Deleting F3 Cosmos DB Free ($CosmosAccount)..." -ForegroundColor Yellow
az cosmosdb delete --name $CosmosAccount --resource-group $ResourceGroup --yes --only-show-errors

Write-Host "Deleting F3 Storage Account ($StorageAccount)..." -ForegroundColor Yellow
az storage account delete --name $StorageAccount --resource-group $ResourceGroup --yes --only-show-errors

Write-Host "`n[OK] F3 cloud resources deleted. Shared foundations in $ResourceGroup remain intact." -ForegroundColor Green
