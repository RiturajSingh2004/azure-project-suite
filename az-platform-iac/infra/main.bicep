targetScope = 'resourceGroup'

@description('Primary Free-Track region (eastus2).')
param primaryLocation string = 'eastus2'

@description('Secondary Free-Track region for SQL & Search capacity fallback (centralus).')
param secondaryLocation string = 'centralus'

@description('Deploy Always-Free Azure SQL module (set false for fast stateless previews without SQL admin password).')
param includeSqlModule bool = false

@description('SQL administrator password when includeSqlModule=true (never hardcoded; pass via Key Vault reference).')
@secure()
param sqlAdminPassword string = ''

var commonTags = {
  suite: 'azure-project-suite'
  track: 'free'
  managedBy: 'bicep-f6'
}

module observability './modules/observability.bicep' = {
  name: 'f6-observability'
  params: {
    location: primaryLocation
    workspaceName: 'law-azsuite-free'
    appInsightsName: 'appi-azsuite-free'
    dailyQuotaGb: '0.1'
    retentionInDays: 30
    tags: commonTags
  }
}

module security './modules/security_identity.bicep' = {
  name: 'f6-security-identity'
  params: {
    location: primaryLocation
    uamiName: 'uami-llm-gateway'
    keyVaultName: 'kv-azsuite-rs04'
    tags: commonTags
  }
}

module acaEnv './modules/aca_environment.bicep' = {
  name: 'f6-aca-environment'
  params: {
    location: primaryLocation
    environmentName: 'cae-azsuite-free'
    workspaceCustomerId: observability.outputs.workspaceCustomerId
    workspaceResourceId: observability.outputs.workspaceId
    tags: commonTags
  }
}

module ragFree './modules/rag_free.bicep' = {
  name: 'f6-rag-free'
  params: {
    primaryLocation: primaryLocation
    searchLocation: secondaryLocation
    storageAccountName: 'stazsuiters04'
    blobContainerName: 'rag-corpus'
    searchServiceName: 'srch-azsuite-rs04'
    cosmosAccountName: 'cosmos-azsuite-rs04'
    tags: commonTags
  }
}

module sqlFree './modules/sql_free.bicep' = if (includeSqlModule) {
  name: 'f6-sql-free'
  params: {
    sqlLocation: secondaryLocation
    sqlServerName: 'sql-azsuite-cus-rs04'
    sqlDatabaseName: 'sqldb-azsuite-analyst'
    adminPassword: sqlAdminPassword
    autoPauseDelayMinutes: 60
    tags: commonTags
  }
}

output workspaceId string = observability.outputs.workspaceId
output keyVaultUri string = security.outputs.keyVaultUri
output acaEnvironmentId string = acaEnv.outputs.environmentId
output searchEndpoint string = ragFree.outputs.searchEndpoint
output cosmosEndpoint string = ragFree.outputs.cosmosEndpoint
