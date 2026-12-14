# 脱敏说明（必读）

本仓库托管在**公开的 GitHub**。提交前做了两类处理：**地址占位**与**口令占位**。

## 1. 地址：全部换成 example.com

| 位置 | 原值 | 现值 |
|---|---|---|
| 流水线 `environment {}` | 真实 IP / 内网域名 | `env.HARBOR_HOST` 等变量，占位 `harbor.example.com` |
| Helm / Dockerfile / 脚本 | `192.168.x.x` | `harbor.example.com`、`jenkins.example.com`、`gitlab.example.com` |
| 应用配置 `application-*.yml` | 内网 IP、公网 IP | `mysql.example.com` |
| `ci/jobs/jenkins-demo-config.xml` | 真实 IP | 占位域名（仅为参数参考，不能直接导入运行） |
| 文档 | 主机 IP 表 | 只写角色，不写地址 |

真实值通过 **Jenkins 全局环境变量** 或本地 **`.env`** 注入，见 [inventory.md](inventory.md) 第 6 节。

## 2. 口令：全部换成 change-me

| 文件 | 原值 | 现值 |
|---|---|---|
| `apps/ms-microservices/*/src/main/resources/application-{dev,fat}.yml` | 明文数据库口令 | `${DB_PASSWORD:change-me}` |
| `deploy/helm/mychart-prod/files/mysql.properties` | `mysql.passwd=<明文>` | `mysql.passwd=change-me` |
| `deploy/helm/mychart-prod/files/redis.properties` | `redis.passwd=<明文>` | `redis.passwd=change-me` |
| `apps/ms-microservices/k8s/mysql.yaml`（Secret，base64） | base64 明文 | base64("change-me") = `Y2hhbmdlLW1l` |
| `apps/ms-microservices/k8s/docker_build.sh` | 硬编码账号口令、写死仓库地址 | `$HARBOR_USER` / `$HARBOR_PASSWORD` / `$HARBOR_HOST` |

Spring 的 `${DB_PASSWORD:change-me}` 保证：不设环境变量也能启动（用默认值），设了就覆盖。

## 3. 重建时要设置的值

| 变量 | 用在哪 | 说明 |
|---|---|---|
| `HARBOR_HOST` / `CHART_REPO` | Jenkins 全局环境变量 | Harbor 域名与 Chart 仓库地址 |
| `GITLAB_REPO` / `GATEWAY_DOMAIN` / `PORTAL_DOMAIN` | Jenkins 全局环境变量 | 源码仓库与对外域名 |
| `DB_PASSWORD` | 微服务 Pod env | MySQL 口令 |
| `HARBOR_PASSWORD` | `docker login` / `helm repo add` / 脚本参数 | Harbor 管理员口令 |
| `JENKINS_TOKEN` | AI 助手 `.env` | Jenkins API Token |
| `DEEPSEEK_API_KEY` | AI 助手 `.env` | DeepSeek 密钥 |

## 4. 提交前自检

```bash
# 1) 不应有真实 IP
git grep -nE '\b([0-9]{1,3}\.){3}[0-9]{1,3}\b' -- ':!*.md'

# 2) 不应有明文口令（properties 里应只有 change-me，yml 里应是 ${...} 占位）
git grep -nE 'passwd\s*=\s*\S+' -- '*.properties'
git grep -nE 'password:\s*[^$]' -- '*.yml'

# 3) 不应有 DeepSeek 密钥
git grep -nE 'sk-[A-Za-z0-9]{20,}' -- ':!*.env.example'
```

任何一条有输出，就说明脱敏被破坏。`sk-` 开头的密钥一旦泄漏请立即在控制台吊销。
