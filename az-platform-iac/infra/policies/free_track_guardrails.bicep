targetScope = 'subscription'

@description('Allowed regions for rg-azsuite-free resources (Free Track guardrail).')
param allowedLocations array = [
  'eastus2'
  'centralus'
  'global'
]

@description('Target Free-Track resource group name.')
param targetResourceGroup string = 'rg-azsuite-free'

// Custom Policy 1: Deny Storage Accounts with public blob access enabled
resource denyPublicBlobDef 'Microsoft.Authorization/policyDefinitions@2023-04-01' = {
  name: 'azsuite-deny-public-blob'
  properties: {
    displayName: 'Azure Project Suite: Deny Storage Accounts with Public Blob Access'
    policyType: 'Custom'
    mode: 'Indexed'
    description: 'Enforces allowBlobPublicAccess=false across Free Track storage accounts.'
    policyRule: {
      if: {
        allOf: [
          {
            field: 'type'
            equals: 'Microsoft.Storage/storageAccounts'
          }
          {
            field: 'Microsoft.Storage/storageAccounts/allowBlobPublicAccess'
            notEquals: false
          }
        ]
      }
      then: {
        effect: 'Deny'
      }
    }
  }
}

// Custom Policy 2: Deny non-Free Azure AI Search SKUs on Free Track
resource denyPaidSearchSkuDef 'Microsoft.Authorization/policyDefinitions@2023-04-01' = {
  name: 'azsuite-require-free-search-sku'
  properties: {
    displayName: 'Azure Project Suite: Require Free SKU on Azure AI Search'
    policyType: 'Custom'
    mode: 'Indexed'
    description: 'Prevents accidental paid Basic/Standard AI Search provisioning inside rg-azsuite-free.'
    policyRule: {
      if: {
        allOf: [
          {
            field: 'type'
            equals: 'Microsoft.Search/searchServices'
          }
          {
            field: 'Microsoft.Search/searchServices/sku.name'
            notEquals: 'free'
          }
        ]
      }
      then: {
        effect: 'Deny'
      }
    }
  }
}

// Custom Policy 3: Audit Key Vaults without RBAC authorization enabled
resource auditKvRbacDef 'Microsoft.Authorization/policyDefinitions@2023-04-01' = {
  name: 'azsuite-audit-kv-rbac'
  properties: {
    displayName: 'Azure Project Suite: Audit Key Vaults Without RBAC Authorization'
    policyType: 'Custom'
    mode: 'Indexed'
    description: 'Ensures Key Vaults disable legacy access policies in favor of Entra RBAC.'
    policyRule: {
      if: {
        allOf: [
          {
            field: 'type'
            equals: 'Microsoft.KeyVault/vaults'
          }
          {
            field: 'Microsoft.KeyVault/vaults/enableRbacAuthorization'
            notEquals: true
          }
        ]
      }
      then: {
        effect: 'Audit'
      }
    }
  }
}

output policyDefinitionIds array = [
  denyPublicBlobDef.id
  denyPaidSearchSkuDef.id
  auditKvRbacDef.id
]
output allowedLocationsConfigured array = allowedLocations
output targetScopeNote string = 'Assign at /subscriptions/${subscription().subscriptionId}/resourceGroups/${targetResourceGroup}'
