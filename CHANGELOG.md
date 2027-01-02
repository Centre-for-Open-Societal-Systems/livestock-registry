# Changelog

Notable changes to the Livestock Registry, newest first, in the format of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versions are the repository version in `init.yaml` (see [release](docs/release.md)). Before this file, the history is
the git log and the pull requests.

## [Unreleased]

### Changed

- A Farmer Registry birth date without estimated age clears the old estimated age.
- The farmer's estimated age from the Farmer Registry appears read-only in the identity section.
- Staff date pickers use Gregorian dates and show a read-only Ethiopian date beside them; the Ethiopian value is not saved.
- The approver is told when the Farmer Registry has no approved farmer with the Farmer ID, and an empty FAN is filled from the farmer at Submit and approval.

### Fixed

- The staff and partner APIs keep idle connections longer than the ingress and the screens do. Before, they closed them after 2 seconds, and a request sent at that moment failed.
- The Breeding window suggests the expected calving date from the breeding date and the species, with the periods of the ODK form. A date changed or cleared by hand stays.
- A cleared Registration, Vaccination or Event date stays empty instead of turning into today, and a stored row without such a date no longer gets today when it is opened. Today is suggested once, in a new row.
- A date outside its limits holds Save and shows its message, also in the window of a table row. Nine dates that end today,
  such as breeding, vaccination and event date, now refuse a future date there too.
- A date left unfinished brings back the date from before it was entered, never a mixture of both.
- The date rules know the date box of widget package 1.2.0 (three boxes for day, month and year) as well.
- An out-of-range date no longer triggers repeated identical validation updates.
- The ARTI logo in the staff portal header shows 32 px tall and no longer overflows the header: openg2p-data is
  pinned to `228300d` (its PR #120; was `7c216d4`).
- A partner (DCI) search for a livestock holding linked to a farmer failed with `SYS-ERR-001`: the response
  template now reads the parent farmer, which the platform attaches as one object, not a list.
- The Animals page left a failed read of its filter lists or holding numbers unhandled (an "Uncaught (in promise)"
  error in the browser console when offline); the reads are now caught and tried again on the next page load.

### Removed

- The Audit Log tab, register and retention task. Existing audit rows stay in the database.
- Staff-role approver rules: approvals name `alex.carter` then `nina.patel`, plus `admin`, as OpenG2P's reference setup names users.
- Reminder emails (vaccination due, approval waiting, expected birth) and outbreak alerts. Overdue vaccinations are
  still flagged every hour.

### Added

- A production release from `main`: `ci/deploy/oan-chart-prod.json` pins the staging-channel rc ATI runs
  (`1.0.0-rc.484`) with ATI's values from oan-helm `environments/ati`, and the operator actions `prod-dry-run` and
  `prod-deploy` on `main` deploy it to ATI (`ci/pipelines/prod.groovy`, `ci/deploy/deploy-prod.sh`): `--atomic`, a
  database backup reference required, and only from the pinned version or one listed in `upgradeFrom`. Rollback
  runbook: `docs/prod-rollback.md`. Guard: `test/test_prod_pin.py`.
- Staff portal roles approve through the workflow engine: Data Validator (change requests) or Intake Validator
  (intake) at stage 1 and Data Supervisor at stage 2, as AWE role rules on the staff portal client
  (`awe_meta_data/70_staff_role_approvers.sql`). Before, only the named officers and `admin` were ever assigned an
  approval task, so a Data Supervisor saw no Approve or Reject buttons.

- A health or vital event can name several diseases: Disease type is a list of LIVESTOCK_DISEASE codes (a jsonb column, a
  multi-select on the form, a list in the ODK transform). Migration `0018_disease_type_list.sql` converts the existing text
  columns.
- `ci/validate.sh` runs every test in `test/` (#264).
- Guard tests for contracts between files that nothing checks at runtime (#265):
  - base model columns match the platform pin; widget data paths, register schemas and the reporting views name real
    columns;
  - the DCI template reads child registers under the keys the platform attaches them by;
  - every seed INSERT has ON CONFLICT;
  - consent scope ids are releasable by the DCI search response;
  - `search_text` is built from real columns;
  - AWE policy keys join across the registry and AWE seeds;
  - every copy of the platform version follows the pin.
- Coverage reports of `livestock-extension/src`, with no minimum yet, and a lint over every Python file with the
  rules in `ruff.toml`. `ci/README.md`: where each check runs (#266).
- `docs/deployment.md`, `docs/release.md` and this changelog.

### Changed

- The staff portal shows the ARTI logo and tab icon: openg2p-data is pinned to `7c216d4` (its PR #119; was `22bdfd8`).
- `scripts/bump-rp-version.sh` moves every copy of the platform version (the pipelines, `ci/refactor` and the
  Dockerfiles), not only the Dockerfiles and the `Jenkinsfile` (#265).

### Fixed

- The staff portal API's startup migration stopped at the schema compatibility step ("cannot insert multiple commands
  into a prepared statement") once that script held two statements, so a Farmer reference without a Fayda ID could
  not be stored and the empty farmer details on livestock records were never filled. Each statement now runs on its
  own.
- The schema migration test that the legacy table rename drops and deletes nothing matched a backspace character
  instead of a word boundary, so it could never fail (#266).
- The dashboard map showed "Error loading map: Failed" and the Region filter offered only "All": the dashboard
  needs Master Data's address for boundaries and location units, and its dev values never set it. The dashboard pin
  in `ci/deploy/oan-chart.json` moves to the oan-helm values that set it.
- On ODK and File Import submissions the date-of-birth and deceased checks were skipped: the animal lookup used a
  separate connection that could not see the animals saved in the same transaction. The lookups now read through
  the section save's own session.
- An animal entered as deceased with today's date of birth was accepted; it is now refused.
- Livestock ODK form v16 refuses event dates before the animal's date of birth, a pregnancy confirmed before its
  breeding date, and the same health event (for a disease, the same disease), recovery date, vaccination, disease or
  breeding entered twice for one animal, so the field officer sees the problem instead of the submission failing in
  ingestion.
- ODK form v16 also refuses a health event, vaccination or breeding for an animal recorded as deceased, and a
  deceased animal born today, as the registry does. Selecting Mortality in ODK Collect was always refused ("Only one
  death (mortality) event..."), because the rule counted the answer before it was saved; it now accepts one.

### Known issues

- The DCI search response's `farmer_info` (phone number, surname, sex, birth date) is always empty: Farmer is not a
  child register of Livestock, so the platform never attaches it to the holding. The given name falls back to the
  holding's `farmer_name`. Listed in `test/test_child_register_keys.py` (`KNOWN_UNATTACHED`).
