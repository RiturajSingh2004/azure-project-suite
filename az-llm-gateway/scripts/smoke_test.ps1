param(
    [string]$BaseUrl = "http://127.0.0.1:8080",
    [string]$ApiKey = ""
)

$ErrorActionPreference = "Stop"
$headers = @{}
if ($ApiKey) {
    $headers["X-API-Key"] = $ApiKey
}

Write-Host "1) GET /livez"
Invoke-RestMethod -Uri "$BaseUrl/livez" -Method Get | ConvertTo-Json -Compress

Write-Host "`n2) GET /readyz"
Invoke-RestMethod -Uri "$BaseUrl/readyz" -Method Get | ConvertTo-Json -Compress

Write-Host "`n3) GET /v1/routes"
Invoke-RestMethod -Uri "$BaseUrl/v1/routes" -Method Get -Headers $headers | ConvertTo-Json -Compress

Write-Host "`n4) POST /v1/chat"
$body = @{
    prompt = "Summarize why Azure Container Apps Consumption scales to zero."
    route = "fast"
    dataset_tag = "smoke_test"
} | ConvertTo-Json

Invoke-RestMethod -Uri "$BaseUrl/v1/chat" -Method Post -Headers $headers -ContentType "application/json" -Body $body | ConvertTo-Json -Depth 4
