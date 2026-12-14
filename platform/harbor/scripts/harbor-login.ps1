<#
.SYNOPSIS
    登录 Harbor（口令不在命令行回显，也不落盘）
.EXAMPLE
    pwsh platform/harbor/scripts/harbor-login.ps1 -User admin
#>
[CmdletBinding()]
param(
    [string]$Registry = "harbor.example.com",
    [string]$User = "admin",
    [string]$Password = $env:HARBOR_PASSWORD
)

$ErrorActionPreference = "Stop"

if (-not $Password) {
    $secure = Read-Host "请输入 Harbor 口令（$User@$Registry）" -AsSecureString
    $Password = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
}

Write-Host "登录 $Registry ..." -ForegroundColor Cyan
$Password | docker login $Registry --username $User --password-stdin
if ($LASTEXITCODE -ne 0) { throw "docker login 失败（检查账号/口令、registry 是否可访问）" }

Write-Host "验证：读取项目列表" -ForegroundColor Cyan
curl.exe -s -u "${User}:${Password}" "http://$Registry/api/v2.0/projects" | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Warning "API 探测失败，但 docker login 已成功" }

Write-Host "完成。" -ForegroundColor Green
