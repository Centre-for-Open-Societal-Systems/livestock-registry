// Operator pipeline: the actions that destroy data, change a release outside the merge path, or need a person to choose.
// On main it deploys prod (ci/pipelines/prod.groovy): prod-dry-run, then prod-deploy.
// Job setup (done once by ASMIT, who is the only person who runs this job): a multibranch job whose Script Path is
// "Jenkinsfile.operator", with automatic branch and webhook triggering suppressed. Every build asks for approval by
// 'admin' before anything runs. Merges to develop and staging never reach this file: ci/pipelines/dev.groovy and
// ci/pipelines/staging.groovy have no parameters and run the default path on their own.
def call() {
    properties([parameters([
        choice(name: 'OPERATOR_ACTION', choices: ['fresh-install', 'connector-plan', 'connector-upgrade', 'prod-dry-run', 'prod-deploy'],
            description: 'develop: fresh-install backs up the New Dev databases, uninstalls the release, DROPS the databases and installs the pinned chart on an empty database. connector-plan prints, changing nothing, what connector-upgrade would do. connector-upgrade builds no images, archives the connector database and upgrades the connector release. main: prod-dry-run (server dry run of the pinned chart on ATI prod, changes nothing), prod-deploy (upgrades the prod release to the chart in ci/deploy/oan-chart-prod.json; needs PROD_BACKUP_REF).'),
        string(name: 'PROD_BACKUP_REF', defaultValue: '',
            description: 'prod-deploy only: the reference of the livestock database backup taken for this deploy (docs/prod-rollback.md). prod-deploy stops without it.')
    ])])
    if (env.CHANGE_ID || !(env.BRANCH_NAME in ['develop', 'main'])) {
        error('The operator pipeline runs only on develop or main, never for a pull request')
    }
    if (!params.OPERATOR_ACTION) {
        currentBuild.result = 'NOT_BUILT'
        echo 'Parameters are registered now. Start the build again with Build with Parameters.'
        return
    }
    if (!currentBuild.getBuildCauses('hudson.model.Cause$UserIdCause')) {
        currentBuild.result = 'NOT_BUILT'
        echo 'Operator actions run only when a person starts them, never from branch indexing or a webhook.'
        return
    }
    def allowed = env.BRANCH_NAME == 'main' ? ['prod-dry-run', 'prod-deploy'] : ['fresh-install', 'connector-plan', 'connector-upgrade']
    if (!(params.OPERATOR_ACTION in allowed)) {
        error("${params.OPERATOR_ACTION} is not an action for ${env.BRANCH_NAME}; choose one of ${allowed}")
    }
    if (params.OPERATOR_ACTION == 'prod-deploy' && !params.PROD_BACKUP_REF?.trim()) {
        error('prod-deploy needs PROD_BACKUP_REF: take the livestock database backup first (docs/prod-rollback.md)')
    }
    // Only ASMIT runs this job: the approval is restricted to the Jenkins 'admin' user.
    input message: "Run '${params.OPERATOR_ACTION}' on ${env.BRANCH_NAME} (PROD_BACKUP_REF=${params.PROD_BACKUP_REF ?: '-'})? fresh-install DROPS the New Dev databases; prod-deploy upgrades ATI prod.", ok: 'Run', submitter: 'admin'
    if (env.BRANCH_NAME == 'main') {
        env.PROD_DRY_RUN = params.OPERATOR_ACTION == 'prod-dry-run' ? '1' : '0'
        env.PROD_BACKUP_REF = params.PROD_BACKUP_REF?.trim() ?: ''
    } else {
        env.NEW_DEV_DELIVERY_ACTION = params.OPERATOR_ACTION
    }
    def delivery
    node {
        checkout scm
        def environment = env.BRANCH_NAME == 'main' ? 'prod' : 'dev'
        delivery = load("ci/pipelines/${environment}.groovy")
    }
    currentBuild.description = "Operator action: ${params.OPERATOR_ACTION}"
    delivery.call()
}
return this
