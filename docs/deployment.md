# Deployment

How the Livestock Registry reaches each environment, and where the detailed procedures are. Each change goes through
Jenkins. Never run `helm` or `psql` against an environment by hand. What has to be in place outside this repository,
and how to check a deploy end to end, is in the [dev runbook](runbook-dev.md).

## What is deployed

| Release | What it is |
| --- | --- |
| `livestock-registry` | The chart `helm/openg2p-livestock-registry`, which wraps the OpenG2P `openg2p-registry` chart at the platform version in its `appVersion`. It runs the six platform images built here: staff-api, staff-ui, partner-api, celery (worker and beat), db-seed and sanity-tests, and the dashboard API. |
| `livestock-connector` | The connector API and UI images (`registry-connector`, `registry-connector-ui`), with the chart in [`ci/connector/chart`](../ci/connector/chart). See [the connector release](../ci/connector/README.md). |
| dashboard UI | See [dashboard delivery](dashboard-delivery.md). On staging it is the release `livestock-registry-dashboard`. |

Image names follow [`ci/image_names.py`](../ci/image_names.py). Farmer, Crop and the shared Commons services
(Keycloak, AWE, ODK Central, MinIO, PostgreSQL) are separate releases with their own delivery.

On install and on every upgrade, the post-install hooks replay the seed (`meta_data/`, `awe_meta_data/`), run the
schema migrations, rebuild the reporting views, sync the ODK geography and the staff access, and run the sanity smoke
tests (`test/sanity`). The seed is written to be replayed: every INSERT has ON CONFLICT.

## Environments

| | Dev (New Dev) | Staging | Production |
| --- | --- | --- | --- |
| Source branch | `develop` | `staging` | `main` |
| Pipeline | [`ci/pipelines/dev.groovy`](../ci/pipelines/dev.groovy) | [`ci/pipelines/staging.groovy`](../ci/pipelines/staging.groovy) | operator actions `prod-dry-run`, `prod-deploy` → [`ci/pipelines/prod.groovy`](../ci/pipelines/prod.groovy) |
| Namespace, release | `livestock`, `livestock-registry` | `live`, `livestock-registry` | `live`, `livestock-registry` (ATI's oan-cluster) |
| Registry UI | `https://livestock-registry.development.oanstaging.com` | `https://livestock-registry.qa.oanstaging.com` | `https://livestock-registry-oan.ati.gov.et` |
| Values | oan-helm `environments/dev/values/livestock.yaml` | oan-helm `environments/staging/values/livestock.yaml` | oan-helm `environments/ati/values/{domain,hosts/livestock,livestock}.yaml` at the pinned commit |
| Chart installed | the chart the build packaged; [`oan-chart.json`](../ci/deploy/oan-chart.json) for a deploy run by hand | the rc of the chart develop built from the same tree | the staging-channel rc pinned in [`oan-chart-prod.json`](../ci/deploy/oan-chart-prod.json) |

### Dev

A develop build validates, builds and pushes the images, packages the chart with them
([`ci/deploy/package-chart.sh`](../ci/deploy/package-chart.sh)) and upgrades the release with that chart
([`ci/deploy/deploy-livestock-dev.sh`](../ci/deploy/deploy-livestock-dev.sh)), which also deploys the dashboard UI. It
then publishes the chart to oan-helm `repository/develop/`. The build has no parameters, so there is no separate
deploy button.

Other actions run from the operator job ([`Jenkinsfile.operator`](../Jenkinsfile.operator)), on `develop` only. A
person starts it, and the Jenkins `admin` user approves each run:

| `OPERATOR_ACTION` | Effect |
| --- | --- |
| `fresh-install` | Archives the registry and ID-generator databases to the New Dev box, uninstalls, drops them and installs again on empty databases ([`ci/deploy/fresh-install-livestock-dev.sh`](../ci/deploy/fresh-install-livestock-dev.sh)). The chart is not published. |
| `connector-plan`, `connector-upgrade` | The connector release only: the plan prints what the upgrade would do; the upgrade archives the connector database first. See [the connector release](../ci/connector/README.md). |

### Staging

A merge into `staging` from `develop` builds nothing. It promotes the chart develop built from the same tree: the same
image digests under an rc version, deployed with oan-helm `scripts/ci/deliver_staging.sh` and the staging values. If
develop never built the tree, the build fails, so staging only runs what New Dev ran first. The connector release
(with the connector images of the same develop build) and the dashboard UI follow in the same build.
`LOAD_SAMPLE_DATA` (off by default) loads the sample records.

### Promote button

In Actions, run **Promote branch** and pick `develop to staging` or `staging to main`. It moves the target branch to the
newest commit of the source branch, without a pull request or a merge commit. It never forces.

- It refuses when a check of that commit is missing, running or red, and names it.
- It refuses when the target branch has commits that the source branch lacks, and lists them. Merge the target branch
  back into the source branch first, with a merge commit.
- With nothing to promote it says so and ends green. A new version number alone is nothing to promote.
- After `develop to staging` it raises the patch number in [`init.yaml`](../init.yaml) with one commit on `develop` and
  starts the checks for that commit that a push to `develop` starts (`PUSH_CHECKS` in `promote.yml`; add a new workflow
  there), because the New Dev build waits for them. A number that already differs from the one on `staging` stays.
  `staging to main` changes no number.
- It ends red when `staging` moved but the number could not be raised, and says so. Run it again: when `staging` has the
  same number as `develop`, it only raises the number. If there is newer content on `develop` by then, it asks for
  another run once the checks of the new commit are green.
- The move starts no GitHub workflow that runs on a push. The checks of the commit are the ones it already has.
- When all checks are green, and right before the move, it sets the commit status `promotion` on that commit. A rule on
  `staging` and `main` can require this status from GitHub Actions, and forbid force pushes and deletion. It cannot
  require the checks themselves: GitHub does not accept a check that was started by hand or by the button.
- The button uses the token of the workflow run, so no branch rule on `develop` may require a pull request or checks
  before a push.

### Production

Production is ATI's oan-cluster. A merge into `main` deploys it, as Farmer's does: the `main` build makes the release
candidate (the chart staging ran, same image digests), publishes it to oan-helm `repository/main/`, then runs
`deploy-prod.sh` with that chart (`BUILT_CHART_DIR`): the server dry run, then the upgrade, with no approval step and no
database backup (decided 2027-01-01). ATI's values, the cluster and the release still come from the pin below, so a
change of ATI's values reaches production through a pin change. Prod may run the pinned chart, one in `upgradeFrom`, or
an older release candidate; a build never replaces a newer one.

The operator job on `main` stays for the pinned chart (a person starts it and the Jenkins `admin` user approves each run):

| `OPERATOR_ACTION` (on `main`) | Effect |
| --- | --- |
| `prod-dry-run` | `helm upgrade --dry-run=server` of the pinned chart with ATI's values. Changes nothing. |
| `prod-deploy` | Upgrades the release to the pinned chart, `--atomic --wait --timeout 30m`. To go back to the pin from a release candidate a merge into `main` deployed, set `PROD_LEAVE_VERSION` to the version prod runs ([prod rollback](prod-rollback.md)). Needs `PROD_BACKUP_REF`, the reference of the database backup taken for this deploy ([prod rollback](prod-rollback.md)). |

[`ci/deploy/oan-chart-prod.json`](../ci/deploy/oan-chart-prod.json) pins:

- the chart: an rc of oan-helm's **staging channel** (`<version>-staging.<n>`, or the earlier `<version>-rc.<n>` line
  ATI was first installed with), so production runs only what UAT ran, from `repository/main/` (older release candidates `repository/staging/`) at a full commit,
  with its SHA-256, source commit and platform version;
- the values: ATI's `environments/ati` files at one oan-helm commit, each with its SHA-256, and `hosts-check.sh`
  from the same commit. A change in oan-helm reaches production only through a new pin;
- `upgradeFrom`: the versions production may be upgraded from. Version order cannot tell an upgrade from a
  downgrade here (`1.0.0-rc.484` and `1.0.0-staging.<n>` are two numbering lines, and the staging build counter can
  restart), so a deploy runs only when production runs the pinned version or one listed here;
- the kubeconfig credential (`prod-livestock-kubeconfig`) and ATI's API server.

[`ci/deploy/deploy-prod.sh`](../ci/deploy/deploy-prod.sh) checks, before Helm changes anything: the kubeconfig,
the archive and values checksums, the running release against the pin, the Secrets, Service and database router
that oan-helm `environments/ati/install/livestock.sh` checks, and every web address with `hosts-check.sh`. The first
install on ATI stays with `livestock.sh` in oan-helm. [`test/test_prod_pin.py`](../test/test_prod_pin.py) guards the pin.

To move production to a new rc: pin it (with the oan-helm commit whose ATI values match it), list the version
production runs in `upgradeFrom`, review the migrations between the two source commits, and run `prod-dry-run`.

## Gates before a deploy

- Every GitHub check of the commit is green ([`ci/deploy/require-green-checks.sh`](../ci/deploy/require-green-checks.sh)).
  This includes `ci/validate.sh`, the native extension tests and the chart lint and render ([CI](../ci/README.md)).
- The rendered release passes the route and Farmer-reference guards (`ci/check-new-dev-routes.py`,
  `ci/refactor/deployment_guard.py`) before Helm runs, and refuses placeholder domains.
- A deploy installs only a chart archive and values checked by SHA-256 against `oan-chart.json`
  (`ci/deploy/oan_chart.py`).

## Rollback and recovery

- Dev: if the upgrade, a rollout, the dashboard UI or the final guard fails, `deploy-livestock-dev.sh` saves the
  diagnostics (`deploy-failure-<build>.txt`) and runs `helm rollback` to the last `deployed` revision
  ([`ci/deploy/release-rollback.sh`](../ci/deploy/release-rollback.sh)), then fails the build. A first install has
  nothing to go back to.
- Staging: if the upgrade fails on a release that had a deployed revision, `deliver_staging.sh` rolls Helm back to
  it, and nothing is published. The connector and dashboard upgrades are `--atomic`.
- A Helm rollback restores the chart and values, not data that hooks or users wrote. Data is restored from a backup.
  On dev, that is the archive `fresh-install` and `connector-upgrade` write before they change a database. Staging
  has no backup step in its pipeline yet.
- Production: `prod-deploy` is `--atomic`, so a failed upgrade returns to the previous revision's objects and images.
  Startup migrations and the db-seed hook are not undone. See [prod rollback](prod-rollback.md).

`ci/pipelines/dev.groovy` still has the stages `Prepare Deploy Values` and `Deploy to Live` for the `staging` branch.
They never run: the `Jenkinsfile` sends `staging` to `staging.groovy`.
