<#
.SYNOPSIS
    构建并推送镜像到 Harbor
.DESCRIPTION
    -App ms              : 构建 apps/ms-microservices/<Service>/Dockerfile
    -App jenkins-slave   : 构建 platform/images/jenkins-slave/Dockerfile.jenkins-slave-21
.EXAMPLE
    pwsh platform/harbor/scripts/build-and-push.ps1 -App ms -Service portal-service -Tag 12
    pwsh platform/harbor/scripts/build-and-push.ps1 -App jenkins-slave -Tag 2.580.3-jdk21-r3
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("ms", "jenkins-slave")]
    [string]$App,

    [string]$Service,
    [string]$Tag = "latest",
    [string]$Registry = "harbor.example.com",
    [string]$User = "admin",
    [string]$Password = $env:HARBOR_PASSWORD
)

$ErrorActionPreference = "Stop"
$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "../../..")

if (-not $Password) {
    $secure = Read-Host "请输入 Harbor 口令（$User@$Registry）" -AsSecureString
    $Password = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
}

$Password | docker login $Registry --username $User --password-stdin
if ($LASTEXITCODE -ne 0) { throw "docker login 失败" }

switch ($App) {
    "ms" {
        if (-not $Service) { throw "构建 ms 镜像必须指定 -Service（如 portal-service）" }
        $context = Join-Path $repoRoot "apps/ms-microservices/$Service"
        $dockerfile = Join-Path $context "Dockerfile"
        if (-not (Test-Path $dockerfile)) {
            $biz = Join-Path $context "$Service-biz"
            if (Test-Path (Join-Path $biz "Dockerfile")) { $context = $biz; $dockerfile = Join-Path $biz "Dockerfile" }
        }
        $image = "$Registry/ms/$Service`:$Tag"
    }
    "jenkins-slave" {
        $context = Join-Path $repoRoot "platform/images/jenkins-slave"
        $dockerfile = Join-Path $context "Dockerfile.jenkins-slave-21"
        $image = "$Registry/library/jenkins-slave-jdk:$Tag"
    }
}

if (-not (Test-Path $dockerfile)) {
    throw "找不到 Dockerfile：$dockerfile（微服务需先 mvn package 生成 target/*.jar）"
}

Write-Host "构建 $image" -ForegroundColor Cyan
Write-Host "  上下文: $context"
docker build -t $image -f $dockerfile $context
if ($LASTEXITCODE -ne 0) { throw "docker build 失败" }

Write-Host "推送 $image" -ForegroundColor Cyan
docker push $image
if ($LASTEXITCODE -ne 0) { throw "docker push 失败" }

Write-Host "完成：$image" -ForegroundColor Green
