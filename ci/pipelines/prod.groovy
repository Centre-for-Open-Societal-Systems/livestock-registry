// The operator actions prod-dry-run and prod-deploy on main (ci/pipelines/operator.groovy): the pinned chart of
// ci/deploy/oan-chart-prod.json on prod (ATI's oan-cluster, release livestock-registry in namespace live), to redeploy it
// or go back to it. A merge into main deploys its own release candidate (ci/pipelines/main.groovy). ATI allows only the Jenkins
// controller's address, so the stage runs on the built-in node's label 'ati-prod-deploy', as Farmer's prod deploy does.
// ci/deploy/deploy-prod.sh does the work; prod-deploy needs PROD_BACKUP_REF (docs/prod-rollback.md).
def call() {
    node('ati-prod-deploy') {
        timestamps {
            timeout(time: 45, unit: 'MINUTES') {
                stage(env.PROD_DRY_RUN == '1' ? 'Prod dry run' : 'Deploy prod') {
                    checkout scm
                    withEnv(['KUBECONFIG_CREDENTIAL=prod-livestock-kubeconfig', "DRY_RUN=${env.PROD_DRY_RUN ?: '0'}"]) {
                        withCredentials([file(credentialsId: 'prod-livestock-kubeconfig', variable: 'KUBECONFIG')]) {
                            sh 'bash ci/deploy/deploy-prod.sh'
                        }
                    }
                }
            }
        }
    }
}
return this
