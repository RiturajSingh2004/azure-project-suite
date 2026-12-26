<#
.SYNOPSIS
  Idempotently configures passwordless GitHub Actions OIDC Federated Credentials for F6:
    - Creates User-Assigned Managed Identity 'uami-gh-oidc-ci' in rg-azsuite-free
    - Assigns strictly READ-ONLY 'Reader' role on rg-azsuite-free (zero write/delete rights)
    - Adds GitHub OIDC Federated Identity Credentials for main branch & pull requests
    - Prints the non-secret repo variables (AZURE_CI_CLIENT_ID, AZURE_TENANT_ID, AZURE_SUBSCRIPTION_ID)
      for `gh variable set` — ZERO stored Azure client secrets!
#>
param(
    [string]$ResourceGroup = "rg-azsuite-free",
    [string]$Location = "eastus2",
    [string]$IdentityName = "uami-gh-oidc-ci",
    [string]$GitHubRepo = "RiturajSingh2004/azure-project-suite"
)

$ErrorActionPreference = "Stop"

$subId = az account show --query id -o tsv --only-show-errors
$tenantId = az account show --query tenantId -o tsv --only-show-errors
$rgScope = "/subscriptions/$subId/resourceGroups/$ResourceGroup"

Write-Host "=== 1/3 Creating/Verifying OIDC CI Managed Identity ($IdentityName) ===" -ForegroundColor Cyan
az identity create --name $IdentityName --resource-group $ResourceGroup --location $Location --only-show-errors | Out-Null
$clientId = az identity show -n $IdentityName -g $ResourceGroup --query clientId -o tsv --only-show-errors
$principalId = az identity show -n $IdentityName -g $ResourceGroup --query principalId -o tsv --only-show-errors

Write-Host "=== 2/3 Assigning Least-Privilege Reader Role on $ResourceGroup ===" -ForegroundColor Cyan
$prev = $ErrorActionPreference
$ErrorActionPreference = "Continue"
az role assignment create `
    --assignee-object-id $principalId `
    --assignee-principal-type ServicePrincipal `
    --role "Reader" `
    --scope $rgScope `
    --only-show-errors 2>$null | Out-Null
$ErrorActionPreference = $prev

Write-Host "=== 3/3 Creating GitHub OIDC Federated Credentials (main + pull_request) ===" -ForegroundColor Cyan
$creds = @(
    @{ Name = "gh-main-branch"; Subject = "repo:${GitHubRepo}:ref:refs/heads/main" },
    @{ Name = "gh-pull-requests"; Subject = "repo:${GitHubRepo}:pull_request" }
)
foreach ($c in $creds) {
    az identity federated-credential create `
        --name $c.Name `
        --identity-name $IdentityName `
        --resource-group $ResourceGroup `
        --issuer "https://token.actions.githubusercontent.com" `
        --subject $c.Subject `
        --audience "api://AzureADTokenExchange" `
        --only-show-errors | Out-Null
    Write-Host "  [OK] Federated credential '$($c.Name)' -> $($c.Subject)"
}

Write-Host "`n=== OIDC Setup Complete (Zero Secrets Stored) ===" -ForegroundColor Green
Write-Host "Run these commands to wire GitHub Actions variables:"
Write-Host "  gh variable set AZURE_CI_CLIENT_ID --body `"$clientId`""
Write-Host "  gh variable set AZURE_TENANT_ID --body `"$tenantId`""
Write-Host "  gh variable set AZURE_SUBSCRIPTION_ID --body `"$subId`""
