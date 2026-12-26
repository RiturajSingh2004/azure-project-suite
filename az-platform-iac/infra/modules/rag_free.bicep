@description('Primary Azure region for Blob Storage and Cosmos DB Free.')
param primaryLocation string = 'eastus2'

@description('Azure region for Azure AI Search Free (centralus fallback when eastus2 shared free capacity is full).')
param searchLocation string = 'centralus'

@description('Storage account name for F3 raw RAG corpus.')
param storageAccountName string = 'stazsuiters04'

@description('Blob container name for RAG corpus JSONL.')
param blobContainerName string = 'rag-corpus'

@description('Azure AI Search Free service name.')
param searchServiceName string = 'srch-azsuite-rs04'

@description('Cosmos DB NoSQL Free account name.')
param cosmosAccountName string = 'cosmos-azsuite-rs04'

@description('Common resource tags.')
param tags object = {}

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageAccountName
  location: primaryLocation
  tags: tags
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    supportsHttpsTrafficOnly: true
  }
}

resource blobServices 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storage
  name: 'default'
}

resource ragContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobServices
  name: blobContainerName
  properties: {
    publicAccess: 'None'
  }
}

resource searchService 'Microsoft.Search/searchServices@2024-06-01-preview' = {
  name: searchServiceName
  location: searchLocation
  tags: tags
  sku: {
    name: 'free'
  }
  properties: {
    replicaCount: 1
    partitionCount: 1
    hostingMode: 'default'
    publicNetworkAccess: 'enabled'
    authOptions: {
      aadOrApiKey: {
        aadAuthFailureMode: 'http401WithBearerChallenge'
      }
    }
  }
}

resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' = {
  name: cosmosAccountName
  location: primaryLocation
  tags: tags
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    enableFreeTier: true
    minimalTlsVersion: 'Tls12'
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }
    capabilities: [
      {
        name: 'EnableNoSQLVectorSearch'
      }
      {
        name: 'EnableNoSQLFullTextSearch'
      }
    ]
    locations: [
      {
        locationName: primaryLocation
        failoverPriority: 0
        isZoneRedundant: false
      }
    ]
  }
}

output storageAccountId string = storage.id
output searchEndpoint string = 'https://${searchService.name}.search.windows.net'
output cosmosEndpoint string = cosmosAccount.properties.documentEndpoint
