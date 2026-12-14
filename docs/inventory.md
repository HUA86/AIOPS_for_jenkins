# 资产清单

> 地址一律写占位符；真实值见 Jenkins 全局环境变量或本地 `.env`。

## 1. 命名空间与工作负载

| 命名空间 | 工作负载 | 说明 |
|---|---|---|
| `default` | `deploy/jenkins` | Jenkins 控制器，1 副本，NFS PVC |
| `default` | `svc/jenkins` | NodePort 80→8080（30008）、50000（30718） |
| `ms` | 各微服务（Helm release） | 示例部署 |
| `ingress-nginx` | `ingress-nginx-controller` | 集群入口 |

## 2. Harbor 镜像

| 项目 | 仓库 | 用途 |
|---|---|---|
| `library` | `jenkins` | Jenkins 控制器镜像（可选自建） |
| `library` | `jenkins-slave-jdk` | **构建代理镜像** |
| `ms` | `gateway-service` / `portal-service` / `product-service` / `order-service` / `stock-service` | 微服务运行镜像 |

Dockerfile 位置：

| 镜像 | Dockerfile |
|---|---|
| 微服务 | `apps/ms-microservices/<service>/Dockerfile` |
| 构建代理 | `platform/images/jenkins-slave/Dockerfile.jenkins-slave-21` |

> AI 助手 `apps/devops-copilot` **不产镜像**，没有 Dockerfile，也没有 Chart。

## 3. Helm Chart

| Chart | 版本 | 位置 | 用途 |
|---|---|---|---|
| `mychart-prod` | 0.1.0 | `deploy/helm/mychart-prod` | 微服务通用模板（deployment / service / ingress / configmap） |

## 4. Jenkins Job

| Job | 类型 | 参数 | 配置来源 |
|---|---|---|---|
| `jenkins-demo` | Pipeline (Declarative) | Branch / Service / Chart / Replicas / Namespace | `ci/pipelines/ms-pipeline.groovy`（推荐）；`ci/jobs/jenkins-demo-config.xml` 为脱敏快照 |

## 5. Jenkins 凭证（只记录 ID，不含内容）

| Credential ID | 类型 | 用途 |
|---|---|---|
| `gitlab-root` | Username/Password | 拉取 GitLab 源码 |
| `harbor-admin` | Username/Password | `docker login` + `helm repo add` |
| `k8s-admin-kubeconfig` | Secret file | `helm upgrade` / `kubectl` 连接集群 |
| `registry-pull-secret` | docker-registry Secret（集群内） | 节点拉取私有镜像 |

> 原始导出里 harbor / kubeconfig 的 ID 是随机 UUID，本仓库统一改成上表的可读名字；
> 也可以把 `.groovy` 里的 ID 改回你环境已有的。

## 6. 流水线环境变量（Jenkins Global Properties）

| 变量 | 含义 | 仓库内占位默认值 |
|---|---|---|
| `HARBOR_HOST` | Harbor 域名 / 镜像前缀 | `harbor.example.com` |
| `CHART_REPO` | ChartMuseum 地址 | `http://harbor.example.com/chartrepo/ms` |
| `GITLAB_REPO` | 微服务源码仓库 | `http://gitlab.example.com:88/root/ms.git` |
| `GATEWAY_DOMAIN` | 网关域名 | `gateway.example.com` |
| `PORTAL_DOMAIN` | 门户域名 | `portal.example.com` |

## 7. 本地运行 AI 助手所需配置

| 变量 | 说明 |
|---|---|
| `JENKINS_URL` | Jenkins 地址（含端口） |
| `JENKINS_USERNAME` / `JENKINS_TOKEN` | Jenkins 账号与 API Token |
| `DEEPSEEK_API_KEY` | DeepSeek 密钥 |
| `DEEPSEEK_MODEL` | 默认 `deepseek-v4-pro` |
