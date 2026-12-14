# 启动脚本：优先用当前环境的 python，找不到就用 PATH 里的
$ErrorActionPreference = "Stop"

$python = if ($env:VIRTUAL_ENV) { Join-Path $env:VIRTUAL_ENV "Scripts\python.exe" } else { "python" }
if (-not (Test-Path $python)) { $python = "python" }

Write-Host "使用解释器: $python" -ForegroundColor Cyan
& $python -m streamlit run "$PSScriptRoot\app.py" --server.headless=true @args
