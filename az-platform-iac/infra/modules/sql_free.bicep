@description('Azure region for Always-Free Azure SQL (centralus selected via SQL Capabilities API).')
param sqlLocation string = 'centralus'

@description('Azure SQL logical server name.')
param sqlServerName string = 'sql-azsuite-cus-rs04'

@description('Always-Free Serverless database name.')
param sqlDatabaseName string = 'sqldb-azsuite-analyst'

@description('SQL administrator login name.')
param adminLogin string = 'azsuiteadmin'

@description('SQL administrator password (passed securely from Key Vault / parameter override at deploy time).')
@secure()
param adminPassword string

@description('Idle auto-pause delay in minutes.')
param autoPauseDelayMinutes int = 60

@description('Common resource tags.')
param tags object = {}

resource sqlServer 'Microsoft.Sql/servers@2023-08-01-preview' = {
  name: sqlServerName
  location: sqlLocation
  tags: tags
  properties: {
    administratorLogin: adminLogin
    administratorLoginPassword: adminPassword
    version: '12.0'
    minimalTlsVersion: '1.2'
    publicNetworkAccess: 'Enabled'
  }
}

resource sqlDb 'Microsoft.Sql/servers/databases@2023-08-01-preview' = {
  parent: sqlServer
  name: sqlDatabaseName
  location: sqlLocation
  tags: tags
  sku: {
    name: 'GP_S_Gen5'
    tier: 'GeneralPurpose'
    family: 'Gen5'
    capacity: 2
  }
  properties: {
    collation: 'SQL_Latin1_General_CP1_CI_AS'
    maxSizeBytes: 34359738368
    minCapacity: json('0.5')
    autoPauseDelay: autoPauseDelayMinutes
    useFreeLimit: true
    freeLimitExhaustionBehavior: 'AutoPause'
    requestedBackupStorageRedundancy: 'Local'
  }
}

output sqlServerFqdn string = sqlServer.properties.fullyQualifiedDomainName
output sqlDatabaseId string = sqlDb.id
