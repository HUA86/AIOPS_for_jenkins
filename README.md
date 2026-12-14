# AIOPS_for_jenkins

一套 **CI/CD 资产仓库**：把微服务源码、Jenkins 部署清单、构建代理镜像定义、Helm Chart、
Pipeline 全部收拢到一处，任何人 clone 下来都能照着复现整条发布链。

同时附赠一个**独立的 AI 运维助手**（`apps/devops-copilot`）：它只是"能跑起来的项目"，
不接入 CI/CD，也没有镜像和 Chart —— 想用就在本机 `streamlit run` 起来。

```
① 微服务交付链（本仓库核心）
   源码 → Maven → 镜像 → Harbor → Helm → K8s
                    ↑
              Jenkins Pipeline

② AI 运维助手（独立）
   streamlit run app.py  →  浏览器里用中文操作 Jenkins
```

## 仓库结构

```
.
├── apps/
│   ├── ms-microservices/      Spring Cloud 微服务（8 个 Maven 模块 + 各服务 Dockerfile + k8s 清单）
│   └── devops-copilot/        AI 运维助手（Streamlit + DeepSeek + Jenkins REST API，纯本地项目）
├── ci/
│   ├── pipelines/ms-pipeline.groovy    微服务发布流水线（Jenkinsfile）
│   └── jobs/jenkins-demo-config.xml    Jenkins Job 配置快照（已脱敏）
├── deploy/
│   ├── helm/mychart-prod/     微服务通用 Helm Chart（0.1.0）
│   └── k8s/jenkins/           Jenkins Deployment / Service / PVC / SA（kustomize）
├── platform/
│   ├── harbor/                Harbor 项目与镜像清单、登录/构建/拉取脚本
│   └── images/jenkins-slave/  Jenkins 构建代理镜像的 Dockerfile 与依赖准备脚本
├── docs/                      架构、清单、重建手册、脱敏说明
└── scripts/verify-env.ps1     环境自检
```

## 不写死地址：所有主机名都是占位符

仓库是公开的，**不含任何真实 IP、内网域名或口令**。所有环境相关的值统一用
`example.com` 域名占位，由两处注入：

| 场景 | 注入方式 |
|---|---|
| 本地运行 AI 助手 | `apps/devops-copilot/.env`（复制 `.env.example`，已被 gitignore） |
| Jenkins 流水线 | Jenkins → Manage Jenkins → System → **Global properties → Environment variables** |

流水线读取的变量：

| 变量 | 含义 | 占位默认值 |
|---|---|---|
| `HARBOR_HOST` | Harbor 域名（也是镜像仓库前缀） | `harbor.example.com` |
| `CHART_REPO` | ChartMuseum 地址 | `http://harbor.example.com/chartrepo/ms` |
| `GITLAB_REPO` | 微服务源码仓库 | `http://gitlab.example.com:88/root/ms.git` |
| `GATEWAY_DOMAIN` | 网关对外域名 | `gateway.example.com` |
| `PORTAL_DOMAIN` | 门户对外域名 | `portal.example.com` |

自己部署时，把上表填成真实值即可，**不需要改代码**。

## 快速开始

```bash
# 0. 自检（先填 -JenkinsHost / -HarborHost 等参数）
pwsh scripts/verify-env.ps1 -JenkinsHost <jenkins-host> -HarborHost <harbor-host>

# 1. 部署 Jenkins
kubectl apply -k deploy/k8s/jenkins

# 2. 构建构建代理镜像（首次）
pwsh platform/harbor/scripts/build-and-push.ps1 -App jenkins-slave -Tag 2.580.3-jdk21-r3

# 3. 推送 Chart
helm repo add myrepo <chart-repo> --username admin --password <password>
helm push deploy/helm/mychart-prod myrepo

# 4. 建 Job：Pipeline script from SCM → 本仓库 → ci/pipelines/ms-pipeline.groovy
# 5. Build with Parameters → 选 Service / Replicas / Namespace
```

跑 AI 助手：

```powershell
cd apps/devops-copilot
copy .env.example .env      # 填 JENKINS_URL / JENKINS_TOKEN / DEEPSEEK_API_KEY
pip install -r requirements.txt
streamlit run app.py
```

## 文档

| 文档 | 内容 |
|---|---|
| [docs/architecture.md](docs/architecture.md) | 组件关系、流水线阶段、端口 |
| [docs/inventory.md](docs/inventory.md) | 镜像 / Chart / Job / 凭证 / 环境变量清单 |
| [docs/rebuild-runbook.md](docs/rebuild-runbook.md) | 从裸集群到跑通第一条流水线 |
| [docs/secrets.md](docs/secrets.md) | 哪些值被脱敏、重建时要填什么 |

## 安全约定

- 公开仓库，**不含真实 IP / 内网域名 / 口令**：地址用 `example.com` 占位，口令用 `change-me` 占位；
- Jenkins 凭证只保留 **credentialId** 引用，凭证内容在 Jenkins 里；
- `.env`、`*.tar.gz`、`releases/` 已在 `.gitignore` 中排除。

## 上游与许可

`apps/ms-microservices` 来自教学项目 `simple-microservice`（Apache-2.0，见目录内 `LICENSE`），
为便于一键发布补充了各服务 Dockerfile 与 `k8s/` 清单。`apps/devops-copilot` 为本仓库自研。
