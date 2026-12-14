<#
.SYNOPSIS
    环境自检：本仓库依赖的主机、端口、命令行工具是否就绪
.EXAMPLE
    pwsh scripts/verify-env.ps1 -JenkinsHost <jenkins-host> -HarborHost <harbor-host> -GitLabHost <gitlab-host>
#>
[CmdletBinding()]
param(
    [string]$JenkinsHost = "jenkins.example.com",
    [int]$JenkinsPort = 30008,
    [string]$HarborHost = "harbor.example.com",
    [string]$GitLabHost = "gitlab.example.com",
    [int]$GitLabPort = 88,
    [string]$K8sMaster = "k8s-master.example.com"
)

$ErrorActionPreference = "Continue"

function Test-Port([string]$Host, [int]$Port) {
    try {
        $client = [System.Net.Sockets.TcpClient]::new()
        $task = $client.ConnectAsync($Host, $Port)
        $ok = $task.Wait(1500) -and $client.Connected
        $client.Close()
        return $ok
    } catch { return $false }
}

Write-Host "`n== 网络连通性 ==" -ForegroundColor Cyan
$targets = @(
    @{ Name = "Jenkins  UI";   Host = $JenkinsHost; Port = $JenkinsPort },
    @{ Name = "Jenkins agent"; Host = $JenkinsHost; Port = 30718 },
    @{ Name = "Harbor HTTP";   Host = $HarborHost;  Port = 80 },
    @{ Name = "GitLab HTTP";   Host = $GitLabHost;  Port = $GitLabPort },
    @{ Name = "K8s apiserver"; Host = $K8sMaster;   Port = 6443 }
)
foreach ($t in $targets) {
    $ok = Test-Port -Host $t.Host -Port $t.Port
    $mark = if ($ok) { "OK  " } else { "FAIL" }
    $color = if ($ok) { "Green" } else { "Red" }
    Write-Host ("  [{0}] {1,-14} {2}:{3}" -f $mark, $t.Name, $t.Host, $t.Port) -ForegroundColor $color
}

Write-Host "`n== 命令行工具 ==" -ForegroundColor Cyan
foreach ($tool in @("docker", "helm", "kubectl", "git")) {
    $cmd = Get-Command $tool -ErrorAction SilentlyContinue
    if ($cmd) {
        $version = try { (& $tool version --short 2>$null | Select-Object -First 1) } catch { "" }
        Write-Host ("  [OK  ] {0,-8} {1} {2}" -f $tool, $cmd.Source, $version) -ForegroundColor Green
    } else {
        Write-Host ("  [FAIL] {0,-8} 未找到" -f $tool) -ForegroundColor Red
    }
}

Write-Host "`n== 集群 ==" -ForegroundColor Cyan
if (Get-Command kubectl -ErrorAction SilentlyContinue) {
    kubectl get nodes 2>&1 | ForEach-Object { "  $_" }
    kubectl -n default get deploy,svc jenkins 2>&1 | ForEach-Object { "  $_" }
} else {
    Write-Host "  跳过（无 kubectl）" -ForegroundColor Yellow
}

Write-Host "`n提示：Jenkins 地址 http://${JenkinsHost}:${JenkinsPort}；Harbor http://${HarborHost}" -ForegroundColor Yellow
