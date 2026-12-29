// Branch develop_agristack: publish images and chart, then install that chart on the Open Agri Stack server.
def call() {
pipeline {
    agent any
    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        retry(count: 2, conditions: [agent(), nonresumable()])
        timestamps()
        // Checks may wait 30 minutes, and deployment itself can take 20 minutes.
        timeout(time: 150, unit: 'MINUTES')
    }
    environment {
        AWS_REGION = 'ap-south-1'
        OAN_HELM_FORK_CRED_ID = 'oan-helm-fork-token'
    }
    stages {
        stage('Test') {
            steps {
                checkout scm
                script {
                    // Only the job in this folder deploys. In any other job the pipeline ends with the published chart.
                    def deploys = env.JOB_NAME == 'Open Agri Stack/livestock-registry/develop_agristack'
                    env.DEPLOYS = deploys ? 'true' : 'false'
                    // Published tags are never overwritten, and the deploying job counts its builds from 1 again:
                    // 1000 keeps its tags apart from those the publishing job made before it.
                    env.TAG_NUMBER = "${env.BUILD_NUMBER.toInteger() + (deploys ? 1000 : 0)}"
                    env.IMAGE_TAG = sh(returnStdout: true,
                        script: 'python3 ci/image_names.py tag "$BRANCH_NAME" "$TAG_NUMBER"').trim()
                }
                sh 'docker run --rm --network none --entrypoint python -v "$PWD:/work:ro" -w /work openg2p/openg2p-registry-staff-api:1.3.2 ci/refactor/check_port.py . livestock'
                sh 'docker build --quiet -f ci/refactor/profile-tests.Dockerfile -t oan/livestock-reference-tests:rc557 .'
                sh 'docker run --rm --memory=768m --network none --entrypoint bash -v "$PWD:/work:ro" -w /work -e REGISTRY_EXTENSION_MODULE=openg2p_registry_livestock_extension -e PYTHONPATH=/work/livestock-extension/src oan/livestock-reference-tests:rc557 ci/validate.sh --native'
            }
        }
        stage('Checks green') {
            steps {
                withCredentials([usernamePassword(credentialsId: "${OAN_HELM_FORK_CRED_ID}", usernameVariable: 'GH_USER', passwordVariable: 'GH_TOKEN')]) {
                    sh 'REQUIRE_DEVELOP_CHECKS=1 bash ci/deploy/require-green-checks.sh Centre-for-Open-Societal-Systems/livestock-registry "$(git rev-parse --verify HEAD)"'
                }
            }
        }
        stage('Publish images') {
            // Its own Docker login, so that builds on the same host cannot log each other out.
            environment { DOCKER_CONFIG = "${env.WORKSPACE}/.docker-${env.BUILD_TAG}" }
            steps {
                withCredentials([string(credentialsId: 'AWS_ACCOUNT_ID', variable: 'AWS_ACCOUNT_ID'),
                                 [$class: 'AmazonWebServicesCredentialsBinding', credentialsId: 'aws-ecr-creds']]) {
                    script { env.ECR_REGISTRY = "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com" }
                    // Our images in the chart. Its connector is the public one of the platform; the dashboards are off.
                    sh '''
                        set -eu
                        mkdir -p "$DOCKER_CONFIG"; chmod 700 "$DOCKER_CONFIG"
                        if [ -d "$HOME/.docker/cli-plugins" ]; then ln -sfn "$HOME/.docker/cli-plugins" "$DOCKER_CONFIG/cli-plugins"; fi
                        aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY"
                        rp_version=$(sed -n 's/^ARG RP_VERSION=//p' docker/staff-api/Dockerfile | head -1)
                        test -n "$rp_version"
                        mkdir -p .build
                        : > .build/image-digests.tsv
                        for service in staff-api staff-ui partner-api celery db-seed sanity-tests; do
                            repository=$(python3 ci/image_names.py repository "$service")
                            image="$ECR_REGISTRY/$repository:$IMAGE_TAG"
                            python3 ci/ecr_repository.py ensure "$repository" "$(python3 ci/image_names.py legacy "$service")"
                            docker build --pull --build-arg RP_VERSION="$rp_version" -f "docker/$service/Dockerfile" -t "$image" .
                            docker push "$image"
                            digest=$(aws ecr describe-images --region "$AWS_REGION" --repository-name "$repository" \\
                                --image-ids imageTag="$IMAGE_TAG" --query 'imageDetails[0].imageDigest' --output text)
                            case "$digest" in sha256:*) ;; *) echo "no digest for $repository:$IMAGE_TAG" >&2; exit 1 ;; esac
                            printf '%s\\t%s\\t%s\\n' "$service" "$repository" "$digest" >> .build/image-digests.tsv
                        done
                    '''
                }
                stash name: 'agristack-images', includes: '.build/image-digests.tsv'
            }
        }
        stage('Package chart') {
            agent { label '!oan-ci-deploy && !ati-prod-deploy' }
            options { timeout(time: 15, unit: 'MINUTES') }
            steps {
                checkout scm
                sh 'rm -rf built-chart .build/image-digests.tsv'
                unstash 'agristack-images'
                sh '''
                    set -eu
                    docker build -t "oan-ci/chart-packaging:$IMAGE_TAG" ci/packaging
                    docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/repo" -w /repo \\
                      -e HOME=/tmp -e BRANCH_NAME -e BUILD_NUMBER="$TAG_NUMBER" -e IMAGE_TAG -e ECR_REGISTRY \\
                      "oan-ci/chart-packaging:$IMAGE_TAG" bash ci/deploy/package-chart.sh
                '''
                stash name: 'agristack-built-chart', includes: 'built-chart/**'
            }
        }
        stage('Publish chart') {
            agent { label '!oan-ci-deploy && !ati-prod-deploy' }
            options { timeout(time: 15, unit: 'MINUTES') }
            steps {
                checkout scm
                sh 'rm -rf built-chart'
                unstash 'agristack-built-chart'
                withCredentials([usernamePassword(credentialsId: "${OAN_HELM_FORK_CRED_ID}", usernameVariable: 'GH_USER', passwordVariable: 'GH_TOKEN')]) {
                    sh '''
                        set -eu
                        docker build -t "oan-ci/chart-packaging:$IMAGE_TAG" ci/packaging
                        docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/repo" -w /repo -e HOME=/tmp -e GH_TOKEN \\
                          "oan-ci/chart-packaging:$IMAGE_TAG" bash ci/deploy/publish-chart.sh
                    '''
                }
            }
        }
        stage('Deploy') {
            when {
                beforeAgent true
                environment name: 'DEPLOYS', value: 'true'
            }
            agent { label 'oan-ci-deploy' }
            options { timeout(time: 25, unit: 'MINUTES') }
            steps {
                checkout scm
                sh 'rm -rf built-chart'
                unstash 'agristack-built-chart'
                withCredentials([file(credentialsId: 'agristack-kubeconfig', variable: 'KUBECONFIG')]) {
                    sh 'bash ci/deploy/deploy-agristack.sh livestock-registry agristack livestock.yaml'
                }
            }
        }
    }
    post {
        failure {
            script {
                // A controller without mail must not hide why the build failed.
                try {
                    def author = sh(script: "git log -1 --pretty=format:'%ae'", returnStdout: true).trim()
                    def recipients = ['simretyibeltal@gmail.com', 'pavanns.ns@gmail.com']
                    if (author && !author.contains('noreply')) { recipients = [author] + recipients }
                    mail(to: recipients.unique().join(', '),
                         subject: "Build FAILED: ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                         body: "Build or deploy failed.\n\nJob:     ${env.JOB_NAME}\nConsole: ${env.BUILD_URL}console\n\nJenkins")
                } catch (err) {
                    echo "notification not sent: ${err.message}"
                }
            }
        }
        always {
            sh 'rm -rf "$WORKSPACE/.docker-$BUILD_TAG"'
        }
    }
}
}
return this
