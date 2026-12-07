param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("LOW", "NORMAL", "HIGH")]
    [string]$State
)

$generatorRoot = Split-Path -Parent $PSScriptRoot
$controlFile = Join-Path $generatorRoot "control\scenario.txt"

$State | Set-Content -Path $controlFile -Encoding ascii

Write-Host ("IMS Scenario Lab -> " + $State)
