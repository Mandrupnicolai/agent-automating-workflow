$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$configPath = Join-Path $scriptDir "config.json"

Write-Host "Running agent with config: $configPath"
python (Join-Path $scriptDir "agent.py")
