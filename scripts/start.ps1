# Start DevOps-God Web Control Plane & API
Write-Host "=========================================" -ForegroundColor Green
Write-Host "   LAUNCHING DEVOPS-GOD WEB CONTROL PLANE" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Green
Write-Host "Dashboard: http://127.0.0.1:8000" -ForegroundColor Cyan
Write-Host "API Docs:  http://127.0.0.1:8000/docs" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to terminate." -ForegroundColor Gray

python -m cli.main serve --host 127.0.0.1 --port 8000
