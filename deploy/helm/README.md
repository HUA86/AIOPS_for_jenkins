# Helm Chart

只有微服务通用模板一个 Chart；AI 助手不产镜像、也没有 Chart。

| Chart | 版本 | 说明 |
|---|---|---|
| `mychart-prod` | 0.1.0 | deployment / service / ingress / configmap + `files/*.properties` |

## 约定

- 资源名 = `<chart>-<release>`，标签 `chart` + `release`（见 `templates/_helpers.tpl`）。
- 镜像、副本数、端口、探针、ingress 全部走 values，流水线用 `--set` 覆盖：

```bash
helm upgrade --install portal-service myrepo/mychart-prod \
  --set image.repository=<harbor-host>/ms/portal-service \
  --set image.tag=42 \
  --set replicas=1 \
  --set service.targetPort=8080 \
  --set ingress.enabled=true \
  --set ingress.http.host=<portal-domain> \
  -n ms
```

## 打包与发布

```bash
# 本地校验
helm lint deploy/helm/mychart-prod
helm template portal-service deploy/helm/mychart-prod --set image.tag=test

# 发布到 ChartMuseum
helm repo add myrepo http://<harbor-host>/chartrepo/ms --username admin --password <HARBOR_PASSWORD>
helm push deploy/helm/mychart-prod myrepo
helm repo update
helm search repo myrepo
```

## 版本升级约定

1. 改 `Chart.yaml` 的 `version`（Chart 版本）与 `appVersion`（应用版本）；
2. 重新 `helm push` —— 同名同版本重复推送会被 ChartMuseum 拒绝；
3. 流水线里固定 `--version`，避免拿到不该用的版本。
