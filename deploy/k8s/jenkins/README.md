# Jenkins 部署清单

从现有集群导出的原始 YAML，已剔除 `status` / `resourceVersion` / `uid` / `managedFields`
等集群侧字段，可直接 `kubectl apply -k` 重建。

| 文件 | 内容 | 要点 |
|---|---|---|
| `deployment.yaml` | Jenkins 控制器 | `jenkins/jenkins:2.580.3-jdk21`，1 副本，`Recreate` 策略，启动/就绪探针打在 `/login`，`nodeSelector: k8s-node2`，`fsGroup: 1000` |
| `service.yaml` | NodePort 服务 | 80→8080（节点 30008）、50000（节点 30718） |
| `pvc.yaml` | 数据卷 | 5Gi，`storageClassName: nfs-client`，RWX |
| `serviceaccount.yaml` | 服务账号 | 供 Kubernetes 插件创建构建 Pod |

## 部署

```bash
kubectl apply -k deploy/k8s/jenkins
kubectl -n default rollout status deploy/jenkins
```

## 注意

- **PVC 必须先存在**，否则 Deployment 会一直 Pending；`nfs-client` StorageClass 由
  `nfs-client-provisioner` 提供（集群已有）。
- Jenkins 首次启动的解锁密码：`kubectl -n default exec deploy/jenkins -- cat /var/jenkins_home/secrets/initialAdminPassword`
- `nodeSelector` 固定到 `k8s-node2`；换节点需同时确认 `/tmp/m2` 缓存路径与镜像可达性。
- 集群已安装 Istio，Pod 上加了 `sidecar.istio.io/inject: "false"` 以免干扰 JNLP 长连接。
- 服务账号 `jenkins` 需要 Pod 级 RBAC（创建/删除构建 Pod、读取 Secret），
  这部分权限由集群既有 RoleBinding 提供，不在本目录内。
