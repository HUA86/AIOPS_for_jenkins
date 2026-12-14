<#
.SYNOPSIS
    批量拉取镜像；可选导出为 tar（离线环境用，tar 不提交到 Git）
.EXAMPLE
    pwsh platform/harbor/scripts/pull-images.ps1 -ListFile images.txt -SaveTo .\releases
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ListFile,

    [string]$Registry = "harbor.example.com",
    [string]$User = "admin",
    [string]$Password = $env:HARBOR_PASSWORD,
    [string]$SaveTo
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $ListFile)) { throw "找不到镜像列表：$ListFile" }

if (-not $Password) {
    $secure = Read-Host "请输入 Harbor 口令（$User@$Registry）" -AsSecureString
    $Password = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
}
$Password | docker login $Registry --username $User --password-stdin
if ($LASTEXITCODE -ne 0) { throw "docker login 失败" }

$images = Get-Content $ListFile | Where-Object { $_.Trim() -and -not $_.StartsWith("#") } | ForEach-Object { $_.Trim() }

if ($SaveTo) { New-Item -ItemType Directory -Path $SaveTo -Force | Out-Null }

foreach ($image in $images) {
    Write-Host "拉取 $image" -ForegroundColor Cyan
    docker pull $image
    if ($LASTEXITCODE -ne 0) { Write-Warning "拉取失败：$image"; continue }

    if ($SaveTo) {
        $safe = ($image -replace '[/:]', '_') + ".tar"
        $target = Join-Path $SaveTo $safe
        Write-Host "  导出 -> $target"
        docker save -o $target $image
    }
}

Write-Host "完成。" -ForegroundColor Green
