Set-Location $PSScriptRoot

Start-Process powershell -ArgumentList "-NoExit", "-Command", "conda activate gamepilot; python mcp_server/mcp_external_server.py"

Start-Process powershell -ArgumentList "-NoExit", "-Command", "conda activate gamepilot; python mcp_server/mcp_business_server.py"

Start-Sleep -Seconds 3

Start-Process powershell -ArgumentList "-NoExit", "-Command", "conda activate gamepilot; python a2a_server/market_server.py"

Start-Process powershell -ArgumentList "-NoExit", "-Command", "conda activate gamepilot; python a2a_server/guide_server.py"

Start-Process powershell -ArgumentList "-NoExit", "-Command", "conda activate gamepilot; python a2a_server/commerce_server.py"

Start-Sleep -Seconds 3

Start-Process powershell -ArgumentList "-NoExit", "-Command", "conda activate gamepilot; python api_server.py"

Write-Host "GamePilot startup commands issued!" -ForegroundColor Cyan