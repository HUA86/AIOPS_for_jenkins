# Jenkins 构建代理镜像

流水线里的动态 Pod 使用：

```
harbor.example.com/library/jenkins-slave-jdk:2.580.3-jdk21-r3
```

## 两个 Dockerfile 的关系

| 文件 | 基础镜像 | 说明 |
|---|---|---|
| `Dockerfile.jenkins-slave` | `centos:7` | **基座镜像**，装 git/maven/JDK8/17/21、kubectl、helm、docker CLI |
| `Dockerfile.jenkins-slave-21` | `harbor.example.com/library/jenkins-slave-jdk:1.8` | 在基座上换成 JDK21 作为 agent 运行时，产出 `-r3` 版本 |

## 构建上下文需要额外文件（未入库，体积大且含二进制）

| 文件 | 来源 |
|---|---|
| `jdk-8u45-linux-x64.tar.gz` | Oracle JDK 8 归档 |
| `jdk-17.0.12_linux-x64_bin.rpm` | Oracle JDK 17 RPM |
| `OpenJDK21U-jre_x64_linux_hotspot_21.0.13.1_2.tar.gz` | Adoptium Temurin 21 JRE |
| `agent.jar` | `http://jenkins.example.com:30008/jnlpJars/agent.jar` |
| `kubectl` | `https://dl.k8s.io/release/<version>/bin/linux/amd64/kubectl` |
| `helm` | `https://get.helm.sh/helm-v3.15.0-linux-amd64.tar.gz`（解包取 `linux-amd64/helm`） |
| `docker` | `https://download.docker.com/linux/static/stable/x86_64/docker-<version>.tgz`（取 `docker/docker`） |
| `jenkins-slave-entrypoint` | 启动脚本，内容见下 |

`jenkins-slave-entrypoint` 只需把 inbound agent 拉起，例如：

```bash
#!/bin/sh
exec java -jar /usr/share/jenkins/agent.jar "$@"
```

（实际环境中该脚本由 Jenkins 插件生成，`$@` 里带 `-url`/`-secret`/`-name` 等参数。）

## 一键准备 + 构建

```bash
cd platform/images/jenkins-slave
bash fetch-deps.sh          # 下载 agent.jar / kubectl / helm / docker（JDK 需手工准备）
docker build -f Dockerfile.jenkins-slave      -t harbor.example.com/library/jenkins-slave-jdk:1.8 .
docker build -f Dockerfile.jenkins-slave-21   -t harbor.example.com/library/jenkins-slave-jdk:2.580.3-jdk21-r3 .
docker push harbor.example.com/library/jenkins-slave-jdk:2.580.3-jdk21-r3
```

## Maven 私服

`settings.xml` 已内置内网镜像配置，构建代理把它挂到 `/etc/maven/settings.xml`。
换私服地址时只改这个文件，不要改 Dockerfile。

## 常见问题

| 现象 | 原因 |
|---|---|
| Pod 一直 `ContainerCreating` | 节点拉不到 `jenkins-slave-jdk` 镜像（先在节点 `docker pull` 或配好 `imagePullSecrets`） |
| `docker: command not found` | 构建代理镜像没带 docker CLI，或没挂 `/var/run/docker.sock` |
| `helm: permission denied` | 流水线里的 `chmod +x /usr/bin/helm` 未执行 |
| `mvn` 下载依赖超时 | `settings.xml` 的 mirror 指向的私服不可达 |
