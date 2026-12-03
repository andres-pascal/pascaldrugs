# Inicia Backend (FastAPI :8000) y Frontend (Next.js :3000) en paralelo para Drugs Concomitant Pascal
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Iniciando Pascal Backend (http://127.0.0.1:8000)..." -ForegroundColor Cyan
Start-Process pwsh -ArgumentList "-NoExit", "-Command", "Set-Location '$root\backend'; .\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000"

Write-Host "Iniciando Pascal Frontend (http://localhost:3000)..." -ForegroundColor Green
Start-Process pwsh -ArgumentList "-NoExit", "-Command", "Set-Location '$root\frontend'; npm run dev"
