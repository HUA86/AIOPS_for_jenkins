# Jenkins Job 配置快照

`jenkins-demo-config.xml` 是从运行中的 Jenkins 导出的 `config.xml`（已排除构建历史）。

**注意：这份文件已脱敏** —— 主机地址被替换成 `*.example.com`，直接导入不能运行，
只作为「参数定义长什么样」的参考。

## 推荐做法：不要导入 XML

新建 Pipeline → `Pipeline script from SCM` → 本仓库 →
Script Path = `ci/pipelines/ms-pipeline.groovy`。

好处：流水线跟着代码走，可 review、可回滚；仓库里也不会有第二份脚本副本。

## 如果确实要导入

1. 先把 XML 里的 `harbor.example.com` / `gitlab.example.com` 等换成真实地址；
2. 确认 `credentialId` 与 Jenkins 里的一致；
3. Jenkins → 新建任务 → Import（需 Job Import 插件），或直接写
   `/var/jenkins_home/jobs/<name>/config.xml` 后 `reload`。

## 参数说明

| 参数 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `Branch` | Git Parameter | `dev3` | 发布分支 |
| `Service` | Extended Choice（多选） | 全选 | 形如 `portal-service:8080`，冒号后是端口 |
| `Chart` | Choice | `mychart-prod` | Helm 模板 |
| `Replicas` | Choice | `1` | 副本数 |
| `Namespace` | Choice | `default` | 目标命名空间 |
