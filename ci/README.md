# CI 定义

```
ci/
├── pipelines/
│   └── ms-pipeline.groovy        微服务发布流水线（还原自 job `jenkins-demo` 的内联脚本）
└── jobs/
    └── jenkins-demo-config.xml   Jenkins Job 配置快照（已脱敏，仅供参数参考）
```

> AI 运维助手 `apps/devops-copilot` **不参与 CI/CD**，因此这里没有它的流水线。

## 流水线做了什么

| 阶段 | 动作 | 产物 |
|---|---|---|
| 准备参数 | 参数兜底（首次构建时参数尚未注册） | `EFF_*` 环境变量 |
| 拉取代码 | 按 `Branch` 从 GitLab 检出 | 工作区 |
| 代码编译 | `mvn clean install` + `mvn clean package` | 各服务 jar |
| 构建镜像 | 逐服务 `docker build` + `docker push` | `<harbor>/ms/<service>:<BUILD_NUMBER>` |
| 部署 | `helm upgrade --install myrepo/mychart-prod` | K8s 中的 Deployment/Service/Ingress |

## 需要的 Jenkins 凭证

| ID | 类型 | 用于 | 是否必须 |
|---|---|---|---|
| `gitlab-root` | Username with password | 拉 GitLab 源码 | 是 |
| `harbor-admin` | Username with password | `docker login` + `helm repo add` | 是 |
| `k8s-admin-kubeconfig` | **Secret file**（kubeconfig 内容） | `helm upgrade --kubeconfig` | 是 |

`kubeconfig` 用 Secret file 凭证，脚本里通过 `$KUBECONFIG_FILE` 传给 `helm`。

> 原始 Job 用随机 UUID 作为凭证 ID，本仓库统一改成可读名字；
> 也可以在 `.groovy` 里改回既有 ID。

### 用脚本创建（可选）

```groovy
// Jenkins → Manage Jenkins → Script Console
import com.cloudbees.plugins.credentials.*
import com.cloudbees.plugins.credentials.domains.*
import com.cloudbees.plugins.credentials.impl.*
import org.jenkinsci.plugins.plaincredentials.impl.FileCredentialsImpl

def store = SystemCredentialsProvider.getInstance().getStore()
def domain = Domain.global()
store.addCredentials(domain, new UsernamePasswordCredentialsImpl(
    CredentialsScope.GLOBAL, 'harbor-admin', 'Harbor admin', 'admin', '<HARBOR_PASSWORD>'))
store.addCredentials(domain, new FileCredentialsImpl(
    CredentialsScope.GLOBAL, 'k8s-admin-kubeconfig', 'kubeconfig', 'kubeconfig',
    SecretBytes.fromBytes(new File('/tmp/kubeconfig').bytes)))
```

## 地址从哪来

流水线不写死任何 IP/域名，按下面的顺序取值：

```
Jenkins 全局环境变量  →  占位默认值（*.example.com）
```

需要配置的变量见 [../docs/inventory.md](../docs/inventory.md) 第 6 节。

## 与原始内联脚本的差异

| 项 | 原内联脚本 | 本仓库 |
|---|---|---|
| 形式 | Job 里的 `<script>` 块 | 独立 `.groovy`（SCM + Script Path） |
| 参数 | Jenkins 表单定义 | `parameters {}` 声明（等价） |
| 地址 | 硬编码 IP | 环境变量 + 占位 |
| 凭证 ID | 随机 UUID | 可读名字 |
| kubeconfig | Config File Provider | Secret file 凭证 |

## 语法校验

```bash
curl -s -X POST -u <user>:<token> \
  -F "jenkinsfile=<ci/pipelines/ms-pipeline.groovy" \
  http://<jenkins-host>:30008/pipeline-model-converter/validate
# 期望：Jenkinsfile successfully validated.
```
