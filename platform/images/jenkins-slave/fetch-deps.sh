#!/usr/bin/env bash
# 准备 jenkins-slave 镜像的构建上下文（不含 JDK 安装包，需手工放置）
# 用法：cd platform/images/jenkins-slave && bash fetch-deps.sh
set -euo pipefail

JENKINS_URL="${JENKINS_URL:-http://jenkins.example.com:30008}"
KUBECTL_VERSION="${KUBECTL_VERSION:-v1.32.0}"
HELM_VERSION="${HELM_VERSION:-v3.15.0}"
DOCKER_VERSION="${DOCKER_VERSION:-27.3.1}"

cd "$(dirname "$0")"

echo "==> agent.jar"
curl -fsSL -o agent.jar "${JENKINS_URL}/jnlpJars/agent.jar"

echo "==> kubectl ${KUBECTL_VERSION}"
curl -fsSL -o kubectl "https://dl.k8s.io/release/${KUBECTL_VERSION}/bin/linux/amd64/kubectl"
chmod +x kubectl

echo "==> helm ${HELM_VERSION}"
curl -fsSL -o "helm-${HELM_VERSION}.tgz" "https://get.helm.sh/helm-${HELM_VERSION}-linux-amd64.tar.gz"
tar -xzf "helm-${HELM_VERSION}.tgz" --strip-components=1 -C . "linux-amd64/helm"
rm -f "helm-${HELM_VERSION}.tgz"
chmod +x helm

echo "==> docker cli ${DOCKER_VERSION}"
curl -fsSL -o "docker-${DOCKER_VERSION}.tgz" \
  "https://download.docker.com/linux/static/stable/x86_64/docker-${DOCKER_VERSION}.tgz"
tar -xzf "docker-${DOCKER_VERSION}.tgz" --strip-components=1 -C . "docker/docker"
rm -f "docker-${DOCKER_VERSION}.tgz"
chmod +x docker

cat > jenkins-slave-entrypoint <<'ENTRY'
#!/bin/sh
exec java -jar /usr/share/jenkins/agent.jar "$@"
ENTRY
chmod +x jenkins-slave-entrypoint

echo
echo "已完成。还需要手工放置以下 JDK 安装包："
echo "  jdk-8u45-linux-x64.tar.gz"
echo "  jdk-17.0.12_linux-x64_bin.rpm"
echo "  OpenJDK21U-jre_x64_linux_hotspot_21.0.13.1_2.tar.gz"
echo
echo "然后执行："
echo "  docker build -f Dockerfile.jenkins-slave    -t harbor.example.com/library/jenkins-slave-jdk:1.8 ."
echo "  docker build -f Dockerfile.jenkins-slave-21 -t harbor.example.com/library/jenkins-slave-jdk:2.580.3-jdk21-r3 ."
