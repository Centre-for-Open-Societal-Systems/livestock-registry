# Production rollback

Production is release `livestock-registry` in namespace `live` on ATI's oan-cluster, deployed by every merge into
`main` and by the operator actions on `main` ([deployment](deployment.md#production)). This page is what to do before
`prod-deploy`, and when a release has to go back. A merge into `main` takes no backup (decided 2027-01-01): before
merging a release whose startup or hooks change the database, take the backup below by hand.

## What a Helm rollback does and does not undo

| Changed by an upgrade | Undone by `--atomic` or `helm rollback` |
| --- | --- |
| Kubernetes objects, images, values | Yes |
| Tables and columns added at staff API startup (`create_migrate`, `add_missing_mapped_columns`) | No. Additive; older images ignore them. |
| Migrations of the db-seed hook (`docker/db-seed/migrations/*.sql`, run once each by `apply-migrations.sh` and recorded in `oan_livestock_migrations`) | **No.** Some change a column type (e.g. `0018_disease_type_list.sql`, `disease_type` text → jsonb), which older images may fail on; some rewrite rows in place (e.g. `0015_master_data_gen1_codes.sql`). |
| Seed changes of the db-seed hook (`meta_data/`, `awe_meta_data/`) | **No.** Rows are written in place; rows of a seed file that was deleted stay. |
| Keycloak clients and IAM registration (hooks) | No |

So when an upgrade's startup or hooks changed the database, going back needs the database backup as well.

## Before `prod-deploy`

1. Record the revision to return to: `helm -n live history livestock-registry --max 3`. Use the last revision with
   status `deployed`. A `failed` revision cannot be a rollback target.
2. Back up `livestock_registry` and `livestock_registry_idgenerator` (`pg_dump -Fc` on the registry database host),
   with a checksum, copied off the host. Note the reference.
3. Review the changes between the running chart's source commit and the pinned one (`sourceCommit` in
   `ci/deploy/oan-chart-prod.json`; the running one is `oan.org/source-commit` of its chart): `git log` and
   `git diff --stat` of `docker/db-seed/migrations/`,
   `livestock-extension/src/openg2p_registry_livestock_extension/{app.py,native_schema_compat.sql,meta_data,awe_meta_data}`.
   List the migrations production has not recorded yet (`SELECT id FROM oan_livestock_migrations`), and mark each
   change as additive or one-way.
4. Run `prod-dry-run`, then `prod-deploy` with `PROD_BACKUP_REF` set to the reference from step 2.

## Going back

| Situation | What to do |
| --- | --- |
| `prod-deploy` failed | `--atomic` already restored the previous revision. Check `helm -n live history livestock-registry` and the pods. If the db-seed hook had started, check `oan_livestock_migrations` for the one-way changes from step 3; if any ran, continue as in the last row. |
| Deployed, bad, no one-way change | If the version to go back to is the pin in `oan-chart-prod.json` (the usual case after a merge into `main` deployed a release candidate), run `prod-dry-run`, then `prod-deploy` with `PROD_LEAVE_VERSION` set to the version prod runs now (`helm -n live history livestock-registry --max 1`) and `PROD_BACKUP_REF`; no pull request is needed. To go back to another version, pin it through a pull request to `main` first. The next merge into `main` deploys again, so revert or fix the bad change on `develop` before then. In an emergency the `admin` operator may run `helm -n live rollback livestock-registry <revision> --wait --timeout 15m` first, then revert the pin in git the same day. |
| Deployed, bad, a one-way change ran | Close intake. Restore the backup from step 2, then `helm -n live rollback livestock-registry <revision> --wait --timeout 15m`, then revert the pin in git. |

Do not use the "Return to this version" commands of oan-helm `releases/history/staging/`: they apply the staging
values and `--reset-values`, which would replace ATI's settings.

## After any rollback

- The running image digests equal those of the previous chart (`kubectl -n live get pods -o jsonpath=...imageID`).
- The sanity hook passed (`kubectl -n live logs job/livestock-registry-sanity`), and a staff user can sign in at
  `https://livestock-registry-oan.ati.gov.et`.
- Record the rollback, the backup reference and the revisions in the release ticket.
