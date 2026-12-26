@description('Azure region for observability resources.')
param location string = resourceGroup().location

@description('Log Analytics workspace name.')
param workspaceName string = 'law-azsuite-free'

@description('Application Insights resource name.')
param appInsightsName string = 'appi-azsuite-free'

@description('Hard daily ingestion cap in GB/day (Free Track guardrail: 0.1 GB/day).')
param dailyQuotaGb string = '0.1'

@description('Interactive log retention in days.')
@minValue(30)
@maxValue(90)
param retentionInDays int = 30

@description('Common resource tags.')
param tags object = {}

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: workspaceName
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: retentionInDays
    workspaceCapping: {
      dailyQuotaGb: json(dailyQuotaGb)
    }
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  kind: 'web'
  tags: tags
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
    RetentionInDays: retentionInDays
    IngestionMode: 'LogAnalytics'
  }
}

output workspaceId string = logAnalytics.id
output workspaceCustomerId string = logAnalytics.properties.customerId
output appInsightsId string = appInsights.id
output appInsightsConnectionString string = appInsights.properties.ConnectionString
