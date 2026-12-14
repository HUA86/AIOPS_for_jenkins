# 重建手册：从裸集群到第一条流水线

> 文中 `<...>` 都要换成你自己的值。仓库里不保存任何真实地址与口令。

## 0. 前置检查

```bash
pwsh scripts/verify-env.ps1 -JenkinsHost <jenkins-host> -HarborHost <harbor-host> -GitLabHost <gitlab-host>
kubectl get nodes            # 期望全部 Ready
docker version
helm version                 # v3.15+
```

## 1. Harbor

```bash
# 建项目（若不存在）
curl -u admin:<HARBOR_PASSWORD> -X POST http://<harbor-host>/api/v2.0/projects \
  -H "Content-Type: application/json" \
  -d '{"project_name":"ms","metadata":{"public":"false"}}'

docker login <harbor-host> -u admin -p <HARBOR_PASSWORD>
```

## 2. 构建代理镜像

```bash
pwsh platform/harbor/scripts/build-and-push.ps1 -App jenkins-slave -Tag 2.580.3-jdk21-r3 `
     -Registry <harbor-host>
```

镜像内含 JDK8/11/17/21、Maven、docker CLI、kubectl、helm（详见 `platform/images/jenkins-slave/README.md`）。

## 3. 部署 Jenkins

先按你的集群修改 `deploy/k8s/jenkins/deployment.yaml` 里的 `nodeSelector` 与镜像地址，然后：

```bash
kubectl apply -k deploy/k8s/jenkins
kubectl -n default rollout status deploy/jenkins
kubectl -n default get svc jenkins
```

首次启动：

1. 浏览器打开 `http://<node-ip>:30008`；
2. 解锁密码：`kubectl -n default exec deploy/jenkins -- cat /var/jenkins_home/secrets/initialAdminPassword`
3. 装插件：Pipeline、Kubernetes、Git、Git Parameter、Extended Choice Parameter、
   Credentials Binding、Docker Pipeline；
4. 建管理员账号。

## 4. 配置 Jenkins

### 4.1 凭据（Manage Jenkins → Credentials → System → Global）

| ID | 类型 | 内容 |
|---|---|---|
| `gitlab-root` | Username with password | GitLab 账号 |
| `harbor-admin` | Username with password | Harbor 管理员 |
| `k8s-admin-kubeconfig` | Secret file | 集群 kubeconfig |

### 4.2 全局环境变量（Manage Jenkins → System → Global properties）

```
HARBOR_HOST      = <harbor-host>
CHART_REPO       = http://<harbor-host>/chartrepo/ms
GITLAB_REPO      = http://<gitlab-host>:88/root/ms.git
GATEWAY_DOMAIN   = <gateway-domain>
PORTAL_DOMAIN    = <portal-domain>
```

流水线里的 `environment {}` 会优先读这些值，读不到才用 `example.com` 占位。

### 4.3 Kubernetes 云

- URL：`https://kubernetes.default`，Namespace：`default`
- 用 Jenkins 服务账号；SA 需要 Pod 级 RBAC（创建/删除构建 Pod）

## 5. 推送 Chart

```bash
helm repo add myrepo http://<harbor-host>/chartrepo/ms --username admin --password <HARBOR_PASSWORD>
helm push deploy/helm/mychart-prod myrepo
helm repo update
```

## 6. 建 Job

新建 Pipeline → `Pipeline script from SCM` → 本仓库 → Script Path = `ci/pipelines/ms-pipeline.groovy`。

（`ci/jobs/jenkins-demo-config.xml` 是旧 Job 的脱敏快照，仅作参数参考；直接导入需要自己补地址。）

## 7. 跑第一条流水线

`Build with Parameters` → `Branch=<分支>`、`Service=portal-service:8080`、`Replicas=1`、`Namespace=ms`。

## 8. 验收

```bash
kubectl -n ms get pods
helm -n ms list
curl -I http://<portal-domain>
```

镜像应出现在 Harbor 的 `ms` 项目下。

## 9. 回滚

```bash
helm -n ms history portal-service
helm -n ms rollback portal-service <REVISION>
```
