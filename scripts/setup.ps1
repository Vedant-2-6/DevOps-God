# One-Click Setup Script for Windows
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "   DEVOPS-GOD PLATFORM SETUP & INITIALIZATION" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan

# Check Python
if (Get-Command python -ErrorAction SilentlyContinue) {
    Write-Host "[+] Python detected: $(python --version)" -ForegroundColor Green
} else {
    Write-Host "[-] Python is not installed or not in PATH." -ForegroundColor Red
    exit 1
}

# Install dependencies
Write-Host "`n[*] Installing Python dependencies from requirements.txt..." -ForegroundColor Yellow
python -m pip install -r requirements.txt

Write-Host "`n[+] DevOps-God platform initialized successfully!" -ForegroundColor Green
Write-Host "[*] To start the Web Control Plane: .\scripts\start.ps1" -ForegroundColor Cyan
Write-Host "[*] To run an automated interview demo: .\scripts\demo.ps1" -ForegroundColor Cyan
