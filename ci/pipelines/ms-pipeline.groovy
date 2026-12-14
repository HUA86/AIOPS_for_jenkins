// 微服务发布流水线（由 Jenkins Job `jenkins-demo` 的内联脚本还原为 Jenkinsfile）
//
// 用法：Jenkins → Pipeline script from SCM → 本仓库 → Script Path = ci/pipelines/ms-pipeline.groovy
//
// 环境相关地址不写死在仓库里：优先读 Jenkins 全局环境变量
//   HARBOR_HOST / CHART_REPO / GITLAB_REPO / GATEWAY_DOMAIN / PORTAL_DOMAIN
// 读不到才用 example.com 占位。

pipeline {
    agent {
        kubernetes {
            inheritFrom 'jenkins-slave'
            yaml '''
apiVersion: v1
kind: Pod
spec:
  containers:
    - name: jnlp
      image: "harbor.example.com/library/jenkins-slave-jdk:2.580.3-jdk21-r3"
      imagePullPolicy: IfNotPresent
      volumeMounts:
        - name: docker-sock
          mountPath: /var/run/docker.sock
        - name: maven-cache
          mountPath: /root/.m2

  volumes:
    - name: docker-sock
      hostPath:
        path: /var/run/docker.sock
        type: Socket

    - name: maven-cache
      hostPath:
        path: /tmp/m2
        type: DirectoryOrCreate
'''
        }
    }

    parameters {
        gitParameter branchFilter: '.*', defaultValue: 'dev3', description: '请选择发布的分支',
                     name: 'Branch', quickFilterEnabled: false, selectedValue: 'NONE',
                     sortMode: 'NONE', tagFilter: '*', type: 'PT_BRANCH'
        extendedChoice description: '请选择发布的微服务', multiSelectDelimiter: ',', name: 'Service',
                       quoteValue: false, saveJSONParameterToFile: false, type: 'PT_CHECKBOX',
                       value: 'gateway-service:9999,portal-service:8080,product-service:8010,order-service:8020,stock-service:8030',
                       visibleItemCount: 5
        choice choices: ['mychart-prod'], description: '请选择部署模版', name: 'Chart'
        choice choices: ['1', '3', '5'], description: '请选择Pod副本数', name: 'Replicas'
        choice choices: ['default', 'ms'], description: '请选择命名空间', name: 'Namespace'
    }

    environment {
        // 地址类配置：Jenkins 全局环境变量优先，占位值兜底
        image_registry      = "${env.HARBOR_HOST ?: 'harbor.example.com'}"
        project             = "ms"
        chart_registry      = "${env.CHART_REPO ?: 'http://harbor.example.com/chartrepo/ms'}"
        gateway_domain_name = "${env.GATEWAY_DOMAIN ?: 'gateway.example.com'}"
        portal_domain_name  = "${env.PORTAL_DOMAIN ?: 'portal.example.com'}"
        gitlab_repo         = "${env.GITLAB_REPO ?: 'http://gitlab.example.com:88/root/ms.git'}"

        // 凭证 ID（在 Jenkins → Credentials 中创建，内容不进仓库）
        gitlab_credential_id = "gitlab-root"
        harbor_credential_id = "harbor-admin"
        k8s_kubeconfig_id    = "k8s-admin-kubeconfig"
        image_pull_secret    = "registry-pull-secret"
    }

    stages {
        stage('准备参数') {
            // 首次构建时参数尚未注册（参数定义来自本文件），这里统一兜底
            steps {
                script {
                    env.EFF_BRANCH    = (params.Branch    ?: 'dev3').toString()
                    env.EFF_SERVICE   = (params.Service   ?: 'portal-service:8080').toString()
                    env.EFF_CHART     = (params.Chart     ?: 'mychart-prod').toString()
                    env.EFF_REPLICAS  = (params.Replicas  ?: '1').toString()
                    env.EFF_NAMESPACE = (params.Namespace ?: 'ms').toString()
                    echo "分支=${env.EFF_BRANCH} 服务=${env.EFF_SERVICE} 副本=${env.EFF_REPLICAS} 命名空间=${env.EFF_NAMESPACE}"
                }
            }
        }

        stage('拉取代码') {
            steps {
                checkout scmGit(branches: [[name: "${EFF_BRANCH}"]],
                                extensions: [],
                                userRemoteConfigs: [[credentialsId: "${gitlab_credential_id}",
                                                     url: "${gitlab_repo}"]])
            }
        }

        stage('代码编译') {
            steps {
                sh '''
                    JAVA_HOME=/usr/local/jdk1.8.0_45 mvn clean install \
                      -Dmaven.wagon.http.ssl.insecure=true -Dmaven.wagon.http.ssl.allowall=true
                    JAVA_HOME=/usr/local/jdk1.8.0_45 mvn clean package -Dmaven.test.skip=true
                '''
            }
        }

        stage('构建镜像') {
            steps {
                withCredentials([usernamePassword(credentialsId: "${harbor_credential_id}",
                                                  passwordVariable: 'password',
                                                  usernameVariable: 'username')]) {
                    sh '''
                        docker login -u${username} -p${password} ${image_registry}
                        for service in $(echo ${EFF_SERVICE} | sed 's/,/ /g'); do
                           service_name=${service%:*}
                           image_name=${image_registry}/${project}/${service_name}:${BUILD_NUMBER}
                           cd ${service_name}
                           if ls | grep biz &>/dev/null; then
                              cd ${service_name}-biz
                           fi
                           docker build -t ${image_name} .
                           docker push ${image_name}
                           cd ${WORKSPACE}
                        done
                    '''
                }
            }
        }

        stage('部署到k8s集群') {
            steps {
                withCredentials([usernamePassword(credentialsId: "${harbor_credential_id}",
                                                  passwordVariable: 'password',
                                                  usernameVariable: 'username'),
                                 file(credentialsId: "${k8s_kubeconfig_id}",
                                      variable: 'KUBECONFIG_FILE')]) {
                    sh '''
                        docker login -u${username} -p${password} ${image_registry}
                        chmod +x /usr/bin/helm || true
                        helm repo add --username ${username} --password ${password} myrepo ${chart_registry} || true
                        helm repo update
                    '''
                    sh '''
                        for service in $(echo ${EFF_SERVICE} | sed 's/,/ /g'); do
                           service_name=${service%:*}
                           service_port=${service#*:}
                           image_name=${image_registry}/${project}/${service_name}
                           image_tag=${BUILD_NUMBER}

                           helm_args="--version 0.1.0 myrepo/${EFF_CHART} \
                             --set image.repository=${image_name},image.tag=${image_tag},replicas=${EFF_REPLICAS},imagePullSecret=\"${image_pull_secret}\",service.targetPort=${service_port},livenessProbe.httpGet.port=${service_port},livenessProbe.initialDelaySeconds=60,livenessProbe.timeoutSeconds=5,readinessProbe.httpGet.port=${service_port},readinessProbe.initialDelaySeconds=15,readinessProbe.timeoutSeconds=5 \
                             -n ${EFF_NAMESPACE} --kubeconfig \"$KUBECONFIG_FILE\""

                           if [ ${service_name} == "gateway-service" ]; then
                             helm upgrade --install ${service_name} ${helm_args} \
                               --set ingress.enabled=true,ingress.http.host=${gateway_domain_name}
                           elif [ ${service_name} == "portal-service" ]; then
                             helm upgrade --install ${service_name} ${helm_args} \
                               --set ingress.enabled=true,ingress.http.host=${portal_domain_name}
                           else
                             helm upgrade --install ${service_name} ${helm_args}
                           fi
                        done
                    '''
                }
            }
        }
    }

    post {
        always {
            echo 'pipeline 执行完成!'
        }
        success {
            echo 'pipeline 执行成功!'
        }
        failure {
            echo 'pipeline 执行失败!'
        }
    }
}
