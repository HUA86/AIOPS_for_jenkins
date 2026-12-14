# Harbor

地址：`http://<harbor-host>`（下文用 `harbor.example.com` 占位）
项目：`library`（公共）、`ms`（私有）
Chart 仓库：`http://<harbor-host>/chartrepo/ms`（Harbor 内置 ChartMuseum）

> 本仓库不含任何真实地址，脚本默认值是 `harbor.example.com`，
> 运行前用 `-Registry` 参数或 `HARBOR_HOST` 环境变量传入真实域名。

## 镜像仓库

| 项目 | 仓库 | 用途 | tag 规则 |
|---|---|---|---|
| `library` | `jenkins` | Jenkins 控制器（可选自建） | 版本号 |
| `library` | `jenkins-slave-jdk` | Jenkins 构建代理 | `2.580.3-jdk21-r3` |
| `ms` | `gateway-service` / `portal-service` / `product-service` / `order-service` / `stock-service` | 微服务运行镜像 | `BUILD_NUMBER` |

镜像地址规则：`<harbor-host>/<项目>/<仓库>:<tag>`

> AI 运维助手不产镜像，所以没有对应项目。

## 登录

```powershell
pwsh platform/harbor/scripts/harbor-login.ps1 -Registry <harbor-host> -User admin
# 或
docker login <harbor-host> -u admin -p $env:HARBOR_PASSWORD
```

口令不要写进任何文件，用环境变量 `HARBOR_PASSWORD`，脚本会提示输入。

## 构建并推送

```powershell
# 微服务
pwsh platform/harbor/scripts/build-and-push.ps1 -App ms -Service portal-service -Tag 1 -Registry <harbor-host>

# 构建代理镜像
pwsh platform/harbor/scripts/build-and-push.ps1 -App jenkins-slave -Tag 2.580.3-jdk21-r3 -Registry <harbor-host>
```

## 拉取（新节点 / 离线环境）

```powershell
pwsh platform/harbor/scripts/pull-images.ps1 -ListFile images.txt -Registry <harbor-host>
```

`images.txt` 每行一个镜像地址；加 `-SaveTo releases` 会额外 `docker save` 成 tar（tar 不进 Git）。

## 项目与机器人账号

流水线建议用**机器人账号**而不是管理员：

1. Harbor → 项目 `ms` → 机器人账户 → 新建 → 只勾选 `push`/`pull`；
2. 把生成的名字/令牌存成 Jenkins 凭证（ID `harbor-admin` 可换名）。

## 常见问题

| 现象 | 原因 |
|---|---|
| `denied: requested access to the resource is denied` | 项目不存在，或账号无该项目 push 权限 |
| `unauthorized: project not found, name: xxx` | Harbor 里没有这个项目（镜像已 build 成功，push 才报错） |
| `http: server gave HTTP response to HTTPS client` | Harbor 用 HTTP，需在 daemon 配 `insecure-registries` |
| `helm push` 报 401 | 需要 `--username/--password`，ChartMuseum 不认 docker 登录态 |
| Pod 拉镜像 `ImagePullBackOff` | 缺 `registry-pull-secret`，用 `kubectl create secret docker-registry` 补 |
