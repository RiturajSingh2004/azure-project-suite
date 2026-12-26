param(
    [string]$ResourceGroup = "rg-azsuite-free"
)

$ErrorActionPreference = "Stop"

Write-Host "=== Active Azure Subscription ==="
az account show --query "{name:name, id:id, state:state}" -o table

Write-Host "`n=== Resources in $ResourceGroup ==="
az resource list --resource-group $ResourceGroup --query "[].{Name:name, Type:type, Location:location, Sku:sku.name}" -o table

Write-Host "`n=== Container Apps Scale Config ==="
az containerapp list --resource-group $ResourceGroup --only-show-errors --query "[].{Name:name, MinReplicas:properties.template.scale.minReplicas, MaxReplicas:properties.template.scale.maxReplicas, Fqdn:properties.configuration.ingress.fqdn}" -o table
