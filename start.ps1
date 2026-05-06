# 快速启动脚本（仅供开发环境使用）
# 生产环境请参考 README.md 完整部署指南

Write-Host "🚀 智能分配系统 - 快速启动脚本" -ForegroundColor Green
Write-Host ""

# 检查 Python
Write-Host "📋 检查环境依赖..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ 未检测到 Python，请先安装 Python 3.10+" -ForegroundColor Red
    exit 1
}
Write-Host "✅ $pythonVersion" -ForegroundColor Green

# 检查 Node.js
$nodeVersion = node --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ 未检测到 Node.js，请先安装 Node.js 18+" -ForegroundColor Red
    exit 1
}
Write-Host "✅ Node.js $nodeVersion" -ForegroundColor Green

# 检查 PostgreSQL
$pgStatus = Get-Service -Name postgresql* -ErrorAction SilentlyContinue
if ($null -eq $pgStatus) {
    Write-Host "⚠️ 未检测到 PostgreSQL 服务，请确保已安装并启动" -ForegroundColor Yellow
}
else {
    Write-Host "✅ PostgreSQL 服务已检测" -ForegroundColor Green
}

Write-Host ""
Write-Host "📦 开始安装依赖..." -ForegroundColor Yellow

# 后端依赖
Write-Host "  → 安装后端依赖..." -ForegroundColor Cyan
Set-Location backend

if (-Not (Test-Path "venv")) {
    python -m venv venv
}

.\venv\Scripts\Activate.ps1
pip install -r requirements.txt -q

if (-Not (Test-Path ".env")) {
    Write-Host "  ⚠️ 未找到 .env 文件，请复制 .env.example 并配置" -ForegroundColor Yellow
    Copy-Item .env.example .env
    Write-Host "  → 已创建 .env 模板，请编辑后再启动" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "  必填配置项：" -ForegroundColor Yellow
    Write-Host "    - DATABASE_URL: 数据库连接" -ForegroundColor Gray
    Write-Host "    - ZHIPU_API_KEY: 智谱 AI 密钥" -ForegroundColor Gray
    Write-Host "    - OPENAI_API_KEY: OpenAI 密钥" -ForegroundColor Gray
    Write-Host ""
    Read-Host "配置完成后按回车继续"
}

Set-Location ..

# 前端依赖
Write-Host "  → 安装前端依赖..." -ForegroundColor Cyan
Set-Location frontend

if (-Not (Test-Path "node_modules")) {
    npm install
}

Set-Location ..

Write-Host ""
Write-Host "✅ 依赖安装完成！" -ForegroundColor Green
Write-Host ""

# 提示启动
Write-Host "🚀 启动服务..." -ForegroundColor Yellow
Write-Host ""
Write-Host "请在两个终端分别运行以下命令：" -ForegroundColor Cyan
Write-Host ""
Write-Host "终端 1 - 后端服务：" -ForegroundColor Yellow
Write-Host "  cd backend" -ForegroundColor Gray
Write-Host "  .\venv\Scripts\Activate.ps1" -ForegroundColor Gray
Write-Host "  python -m uvicorn app.main:app --reload" -ForegroundColor Gray
Write-Host ""
Write-Host "终端 2 - 前端服务：" -ForegroundColor Yellow
Write-Host "  cd frontend" -ForegroundColor Gray
Write-Host "  npm run dev" -ForegroundColor Gray
Write-Host ""
Write-Host "访问地址：" -ForegroundColor Green
Write-Host "  前端：http://localhost:3000" -ForegroundColor Cyan
Write-Host "  后端API文档：http://localhost:8000/api/docs" -ForegroundColor Cyan
Write-Host ""

# 询问是否立即启动后端
$startBackend = Read-Host "是否立即启动后端服务？(y/n)"
if ($startBackend -eq "y") {
    Write-Host "启动后端..." -ForegroundColor Yellow
    Set-Location backend
    .\venv\Scripts\Activate.ps1
    python -m uvicorn app.main:app --reload
}
