param(
    [string]$Location = "centralus",
    [string]$ResourceGroup = "rg-azsuite-free",
    [string]$KeyVaultName = "kv-azsuite-rs04",
    [string]$SqlServerName = "sql-azsuite-cus-rs04",
    [string]$DatabaseName = "sqldb-azsuite-analyst",
    [string]$AdminUser = "azsqladmin"
)

$ErrorActionPreference = "Stop"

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

function New-StrongSqlPassword {
    $bytes = New-Object byte[] 18
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $core = ([Convert]::ToBase64String($bytes) -replace '[^a-zA-Z0-9]', '').Substring(0, 16)
    return "Az9!" + $core + "kQ"
}

Write-Host "=== F2 Phase C: Provision Always-Free Azure SQL Serverless ($Location) ===" -ForegroundColor Cyan

# 1. Ensure Microsoft.Sql is Registered
Write-Host "[1/6] Checking Microsoft.Sql resource provider..."
$sqlState = az provider show --namespace Microsoft.Sql --query "registrationState" -o tsv
if ($sqlState -ne "Registered") {
    az provider register --namespace Microsoft.Sql --only-show-errors | Out-Null
    for ($i = 0; $i -lt 18; $i++) {
        Start-Sleep -Seconds 10
        $sqlState = az provider show --namespace Microsoft.Sql --query "registrationState" -o tsv
        if ($sqlState -eq "Registered") { break }
    }
}
if ($sqlState -ne "Registered") { throw "Microsoft.Sql provider state is '$sqlState'" }
Write-Host "  Microsoft.Sql is Registered."

# 2. Seed or retrieve SQL admin & read-only passwords in Key Vault (never echoed)
Write-Host "[2/6] Ensuring SQL passwords exist in Key Vault '$KeyVaultName'..."
if (-not (Test-AzExists { az keyvault secret show --vault-name $KeyVaultName --name "azsql-admin-password" --query "id" -o tsv })) {
    $adminPwd = New-StrongSqlPassword
    az keyvault secret set --vault-name $KeyVaultName --name "azsql-admin-password" --value $adminPwd --only-show-errors | Out-Null
    Write-Host "  Generated and stored 'azsql-admin-password' in Key Vault."
} else {
    $adminPwd = az keyvault secret show --vault-name $KeyVaultName --name "azsql-admin-password" --query "value" -o tsv
    Write-Host "  Reusing existing 'azsql-admin-password' from Key Vault."
}

if (-not (Test-AzExists { az keyvault secret show --vault-name $KeyVaultName --name "azsql-ro-password" --query "id" -o tsv })) {
    $roPwd = New-StrongSqlPassword
    az keyvault secret set --vault-name $KeyVaultName --name "azsql-ro-password" --value $roPwd --only-show-errors | Out-Null
    Write-Host "  Generated and stored 'azsql-ro-password' in Key Vault."
} else {
    Write-Host "  Reusing existing 'azsql-ro-password' from Key Vault."
}

# 3. Create logical Azure SQL Server
Write-Host "[3/6] Creating Azure SQL logical server '$SqlServerName' in '$Location'..."
if (-not (Test-AzExists { az sql server show --name $SqlServerName --resource-group $ResourceGroup --query "id" -o tsv })) {
    az sql server create `
        --name $SqlServerName `
        --resource-group $ResourceGroup `
        --location $Location `
        --admin-user $AdminUser `
        --admin-password $adminPwd `
        --minimal-tls-version 1.2 `
        --only-show-errors `
        --query "{name:name, fqdn:fullyQualifiedDomainName, state:state}" -o table
    if ($LASTEXITCODE -ne 0) { throw "Failed to create SQL server '$SqlServerName' in '$Location'." }
} else {
    Write-Host "  SQL server '$SqlServerName' already exists."
}

# 4. Create Always-Free Serverless SQL Database with HARD AutoPause on monthly limit
Write-Host "[4/6] Creating Always-Free Serverless DB '$DatabaseName' (useFreeLimit=true, AutoPause)..."
if (-not (Test-AzExists { az sql db show --name $DatabaseName --server $SqlServerName --resource-group $ResourceGroup --query "id" -o tsv })) {
    az sql db create `
        --name $DatabaseName `
        --server $SqlServerName `
        --resource-group $ResourceGroup `
        --edition GeneralPurpose `
        --family Gen5 `
        --capacity 2 `
        --compute-model Serverless `
        --use-free-limit true `
        --free-limit-exhaustion-behavior AutoPause `
        --backup-storage-redundancy Local `
        --zone-redundant false `
        --tags track=free project=f2-az-sql-analyst `
        --only-show-errors `
        --query "{name:name, useFreeLimit:useFreeLimit, exhaustionBehavior:freeLimitExhaustionBehavior, status:status, autoPauseDelay:autoPauseDelay}" -o table
    if ($LASTEXITCODE -ne 0) { throw "Failed to create Always-Free DB '$DatabaseName'." }
} else {
    Write-Host "  Database '$DatabaseName' already exists."
}

# 5. Firewall rule for current public IP (required to load & verify from dev laptop)
Write-Host "[5/6] Configuring SQL firewall rule for current client public IP..."
$myIp = (Invoke-RestMethod -Uri "https://api.ipify.org" -TimeoutSec 10).Trim()
az sql server firewall-rule create `
    --resource-group $ResourceGroup `
    --server $SqlServerName `
    --name "AllowDevClientIp" `
    --start-ip-address $myIp `
    --end-ip-address $myIp `
    --only-show-errors `
    --query "{name:name, startIp:startIpAddress, endIp:endIpAddress}" -o table

# 6. Verify Always-Free hard guardrails explicitly
Write-Host "[6/6] Verifying Always-Free guardrails on '$DatabaseName'..."
az sql db show `
    --name $DatabaseName `
    --server $SqlServerName `
    --resource-group $ResourceGroup `
    --query "{name:name, sku:currentSku.name, useFreeLimit:useFreeLimit, exhaustionBehavior:freeLimitExhaustionBehavior, autoPauseDelayMin:autoPauseDelay, maxSizeBytes:maxSizeBytes}" -o table

Write-Host "`n=== F2 Phase C Azure SQL Provisioning Complete ===" -ForegroundColor Green
Write-Host "Server FQDN: $SqlServerName.database.windows.net"
Write-Host "Database   : $DatabaseName (useFreeLimit=true, AutoPause)"
