# 一键跑通：生成数据 → 清洗汇总 → 出看板 → 跑测试
# 用法：在项目根目录执行  pwsh run_all.ps1   （Windows PowerShell 5.1 也可用 powershell -File run_all.ps1）
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host "== 1/4 生成模拟订单数据 ==" -ForegroundColor Cyan
python src/generate_data.py

Write-Host "== 2/4 清洗 + 计算 KPI ==" -ForegroundColor Cyan
python src/analyze.py

Write-Host "== 3/4 生成看板 dashboard.html ==" -ForegroundColor Cyan
python src/build_dashboard.py

Write-Host "== 4/4 运行单元测试 ==" -ForegroundColor Cyan
python -m unittest discover -s tests -v

Write-Host ""
Write-Host "完成。直接用浏览器打开： $root\dashboard.html" -ForegroundColor Green
