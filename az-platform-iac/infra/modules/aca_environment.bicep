@description('Azure region for Container Apps Environment.')
param location string = resourceGroup().location

@description('Container Apps Environment name.')
param environmentName string = 'cae-azsuite-free'

@description('Log Analytics workspace customer ID.')
param workspaceCustomerId string

@description('Log Analytics workspace resource ID (used to look up shared key securely at deploy time).')
param workspaceResourceId string

@description('Common resource tags.')
param tags object = {}

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: last(split(workspaceResourceId, '/'))
}

resource acaEnv 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: environmentName
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: workspaceCustomerId
        sharedKey: workspace.listKeys().primarySharedKey
      }
    }
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
  }
}

output environmentId string = acaEnv.id
output defaultDomain string = acaEnv.properties.defaultDomain
