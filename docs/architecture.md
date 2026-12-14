# 架构说明

## 1. 组件关系

```
                ┌──────────────────────────────┐
                │  GitLab（微服务源码仓库）      │
                └──────────────┬───────────────┘
                               │ checkout（分支参数）
                               ▼
┌──────────────────────────────────────────────────────────────┐
│ Jenkins（K8s 内的 Deployment）                                │
│  ├─ 控制器：Deployment + NFS PVC + ServiceAccount            │
│  └─ 构建代理：Kubernetes 插件动态 Pod                          │
│        镜像：<harbor>/library/jenkins-slave-jdk               │
│        挂载：/var/run/docker.sock、Maven 缓存目录              │
│                                                               │
│  阶段：拉取代码 → 编译 → 构建镜像 → 部署                        │
└───────┬───────────────────────────────┬───────────────────────┘
        │ docker push                   │ helm upgrade
        ▼                               ▼
┌───────────────────────┐      ┌──────────────────────────────┐
│ Harbor                │      │ K8s 集群                     │
│  library/*            │─────▶│  命名空间 ms：各微服务        │
│  ms/*（微服务镜像）    │      │  ingress-nginx 对外           │
│  ChartMuseum          │      └──────────────────────────────┘
└───────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│ AI 运维助手 apps/devops-copilot（独立，不进 CI/CD）            │
│  自然语言 → DeepSeek 解析意图 → Jenkins REST API → 中文报告    │
│  部署方式：任意有 Python 的机器上 streamlit run               │
└──────────────────────────────────────────────────────────────┘
```

所有主机地址在仓库里都是 `example.com` 占位，真实值由 Jenkins 全局环境变量或本地 `.env` 提供。

## 2. 微服务发布流水线（ci/pipelines/ms-pipeline.groovy）

| 阶段 | 动作 | 关键点 |
|---|---|---|
| 拉取代码 | `checkout scmGit(branches: [$Branch])` | 凭证 `gitlab-root` |
| 代码编译 | `mvn clean install` + `mvn clean package -Dmaven.test.skip=true` | JDK1.8，Maven 缓存挂载 |
| 构建镜像 | 逐个服务 `docker build` → `docker push` | tag = `${BUILD_NUMBER}` |
| 部署 | `helm repo add/update` + `helm upgrade --install` | gateway/portal 额外开 ingress |

参数：`Branch`、`Service`（多选，形如 `portal-service:8080`，冒号后是端口）、
`Chart`（mychart-prod）、`Replicas`（1/3/5）、`Namespace`（default/ms）。

## 3. AI 运维助手（apps/devops-copilot）

不改集群、不产镜像，纯本地进程：

```
Streamlit UI → DeepSeekClient（意图解析 / 结果整理）
             → JenkinsService（python-jenkins 调 REST API）
```

分层：`constants / config / models / utils / llm / jenkins / orchestrator / ui`，
70 个离线单测，`pytest` 一条命令跑完。配置优先取环境变量或 `.env`，其次取侧边栏输入。

## 4. 端口约定

| 服务 | 端口 | 说明 |
|---|---|---|
| Jenkins UI | NodePort `30008`（→ 8080） | 任意节点 IP 均可访问 |
| Jenkins agent | NodePort `30718`（→ 50000） | JNLP |
| Harbor | `80` | docker login 用同一地址 |
| ChartMuseum | `/chartrepo/ms` | `helm repo add` |
| GitLab | `88` / SSH `2222` | |
| AI 助手 | `8501` | Streamlit 默认端口 |

> 端口可以保留，地址一律用占位符；换环境只改环境变量，不改文件。

## 5. 存储与调度

- Jenkins 数据持久化在 NFS（`storageClass: nfs-client`，RWX）。
- Jenkins Pod 通过 `nodeSelector` 固定节点（见 `deploy/k8s/jenkins/deployment.yaml`）。
- 构建代理用节点本地目录做 Maven 缓存（hostPath，`DirectoryOrCreate`）。
