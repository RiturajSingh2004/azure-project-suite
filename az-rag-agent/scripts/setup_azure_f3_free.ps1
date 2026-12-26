<#
.SYNOPSIS
  Idempotently provisions Project F3 ($0 Free Track) resources in rg-azsuite-free (eastus2):
    1. Azure Storage Account (Standard_LRS) + blob container 'rag-corpus'
    2. Azure AI Search Free (SKU free, 50 MB cap, aadOrApiKey) + RBAC
    3. Azure Cosmos DB for NoSQL Free (--enable-free-tier true, 1,000 RU/s, 25 GB, DiskANN + Full-Text Search)
  Stores connection secrets in existing Key Vault kv-azsuite-rs04 (zero hardcoded secrets).
#>
param(
    [string]$ResourceGroup = "rg-azsuite-free",
    [string]$Location = "eastus2",
    [string]$KeyVaultName = "kv-azsuite-rs04",
    [string]$StorageAccount = "stazsuiters04",
    [string]$BlobContainer = "rag-corpus",
    [string]$SearchService = "srch-azsuite-rs04",
    [string]$CosmosAccount = "cosmos-azsuite-rs04"
)

$ErrorActionPreference = "Stop"

function Test-AzExists {
    param([scriptblock]$Check)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $null = & $Check 2>$null
        return ($LASTEXITCODE -eq 0)
    } finally {
        $ErrorActionPreference = $prev
    }
}

Write-Host "=== Registering Resource Providers (Microsoft.Storage, Microsoft.Search, Microsoft.DocumentDB) ===" -ForegroundColor Cyan
foreach ($ns in @("Microsoft.Storage", "Microsoft.Search", "Microsoft.DocumentDB")) {
    $state = az provider show --namespace $ns --query "registrationState" -o tsv --only-show-errors
    if ($state -ne "Registered") {
        Write-Host "Registering $ns ..."
        az provider register --namespace $ns --wait --only-show-errors | Out-Null
    } else {
        Write-Host "  [OK] $ns already Registered"
    }
}

$subId = az account show --query id -o tsv --only-show-errors
$meOid = az ad signed-in-user show --query id -o tsv --only-show-errors

# ------------------------------------------------------------------
# 1. Azure Blob Storage (Standard_LRS, Hot, ~60 KB corpus -> <$0.01)
# ------------------------------------------------------------------
Write-Host "`n=== 1/3: Azure Storage Account ($StorageAccount, $Location) ===" -ForegroundColor Cyan
if (-not (Test-AzExists { az storage account show -n $StorageAccount -g $ResourceGroup --only-show-errors })) {
    az storage account create `
        --name $StorageAccount `
        --resource-group $ResourceGroup `
        --location $Location `
        --sku Standard_LRS `
        --kind StorageV2 `
        --min-tls-version TLS1_2 `
        --allow-blob-public-access false `
        --only-show-errors | Out-Null
    Write-Host "  [CREATED] Storage account $StorageAccount"
} else {
    Write-Host "  [OK] Storage account $StorageAccount exists"
}

$storageConn = az storage account show-connection-string -n $StorageAccount -g $ResourceGroup --query connectionString -o tsv --only-show-errors
az storage container create --name $BlobContainer --connection-string $storageConn --only-show-errors | Out-Null
az keyvault secret set --vault-name $KeyVaultName --name "storage-conn" --value $storageConn --only-show-errors | Out-Null
Write-Host "  [OK] Container '$BlobContainer' ready & 'storage-conn' stored in $KeyVaultName"

# ------------------------------------------------------------------
# 2. Azure AI Search Free (SKU free, 50 MB cap, HNSW + BM25 + RRF)
# ------------------------------------------------------------------
$SearchRegions = @("centralus", "eastus", "westus2", "westus3", "canadacentral", "westeurope", "centralindia")
Write-Host "`n=== 2/3: Azure AI Search Free ($SearchService, SKU=free) ===" -ForegroundColor Cyan
if (-not (Test-AzExists { az search service show -n $SearchService -g $ResourceGroup --only-show-errors })) {
    $createdSearch = $false
    foreach ($loc in $SearchRegions) {
        Write-Host "  Trying Azure AI Search Free in '$loc' ..."
        $prev = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        az search service create `
            --name $SearchService `
            --resource-group $ResourceGroup `
            --location $loc `
            --sku free `
            --auth-options aadOrApiKey `
            --aad-auth-failure-mode http401WithBearerChallenge `
            --only-show-errors 2>&1 | ForEach-Object { Write-Host "    $_" }
        $code = $LASTEXITCODE
        $ErrorActionPreference = $prev
        if ($code -eq 0) {
            Write-Host "  [CREATED] Azure AI Search Free $SearchService in $loc" -ForegroundColor Green
            $createdSearch = $true
            break
        }
    }
    if (-not $createdSearch) {
        throw "Could not provision Azure AI Search Free in any candidate region."
    }
} else {
    Write-Host "  [OK] Azure AI Search $SearchService exists"
}

$searchLoc = az search service show -n $SearchService -g $ResourceGroup --query location -o tsv --only-show-errors
$searchScope = "/subscriptions/$subId/resourceGroups/$ResourceGroup/providers/Microsoft.Search/searchServices/$SearchService"
foreach ($role in @("Search Index Data Contributor", "Search Service Contributor")) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    az role assignment create --assignee-object-id $meOid --assignee-principal-type User --role $role --scope $searchScope --only-show-errors 2>$null | Out-Null
    $ErrorActionPreference = $prev
}
$searchKey = az search admin-key show --service-name $SearchService -g $ResourceGroup --query primaryKey -o tsv --only-show-errors
az keyvault secret set --vault-name $KeyVaultName --name "search-api-key" --value $searchKey --only-show-errors | Out-Null
Write-Host "  [OK] Search ($searchLoc) RBAC assigned & 'search-api-key' stored in $KeyVaultName"

# ------------------------------------------------------------------
# 3. Azure Cosmos DB for NoSQL Free (1,000 RU/s, 25 GB, DiskANN + Full-Text)
# ------------------------------------------------------------------
$CosmosRegions = @("eastus2", "centralus", "westus2", "westus3", "eastus")
Write-Host "`n=== 3/3: Azure Cosmos DB NoSQL Free ($CosmosAccount, DiskANN + Full-Text) ===" -ForegroundColor Cyan
if (-not (Test-AzExists { az cosmosdb show -n $CosmosAccount -g $ResourceGroup --only-show-errors })) {
    $createdCosmos = $false
    foreach ($loc in $CosmosRegions) {
        Write-Host "  Trying Cosmos DB NoSQL Free in '$loc' ..."
        $prev = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        az cosmosdb create `
            --name $CosmosAccount `
            --resource-group $ResourceGroup `
            --locations regionName=$loc failoverPriority=0 isZoneRedundant=False `
            --kind GlobalDocumentDB `
            --enable-free-tier true `
            --capabilities EnableNoSQLVectorSearch EnableNoSQLFullTextSearch `
            --default-consistency-level Session `
            --only-show-errors 2>&1 | ForEach-Object { Write-Host "    $_" }
        $code = $LASTEXITCODE
        $ErrorActionPreference = $prev
        if ($code -eq 0) {
            Write-Host "  [CREATED] Cosmos DB NoSQL Free $CosmosAccount in $loc" -ForegroundColor Green
            $createdCosmos = $true
            break
        }
    }
    if (-not $createdCosmos) {
        throw "Could not provision Cosmos DB NoSQL Free in any candidate region."
    }
} else {
    Write-Host "  [OK] Cosmos DB $CosmosAccount exists"
}

$cosmosLoc = az cosmosdb show -n $CosmosAccount -g $ResourceGroup --query location -o tsv --only-show-errors
$cosmosFree = az cosmosdb show -n $CosmosAccount -g $ResourceGroup --query enableFreeTier -o tsv --only-show-errors
$cosmosCaps = az cosmosdb show -n $CosmosAccount -g $ResourceGroup --query "capabilities[].name" -o tsv --only-show-errors
$cosmosKey = az cosmosdb keys list -n $CosmosAccount -g $ResourceGroup --type keys --query primaryMasterKey -o tsv --only-show-errors
az keyvault secret set --vault-name $KeyVaultName --name "cosmos-key" --value $cosmosKey --only-show-errors | Out-Null

Write-Host "`n=== F3 Free Provisioning Summary ===" -ForegroundColor Green
Write-Host "  Storage: https://$StorageAccount.blob.core.windows.net/$BlobContainer ($Location, Standard_LRS)"
Write-Host "  Search : https://$SearchService.search.windows.net ($searchLoc, SKU=free, 50 MB cap)"
Write-Host "  Cosmos : https://$CosmosAccount.documents.azure.com:443/ ($cosmosLoc, enableFreeTier=$cosmosFree, caps=$($cosmosCaps -join ','))"
Write-Host "  Secrets stored in Key Vault '$KeyVaultName': storage-conn, search-api-key, cosmos-key"
