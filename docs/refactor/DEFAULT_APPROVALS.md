# OpenG2P default approval configuration

The native AWE integration is used, without registering the geographic service
(geographic approval was deferred on 27 October 2026). The policy pattern is the
upstream Farmer 1.2 example under this registry's own `.default` keys: two
sequential stages, `on_empty=block`. Since 28 October 2026 each stage completes
on one decision (`mode=any-n`, `mode_value=1`) from either the named officer or
`admin`: First approval lists `alex.carter` and `admin`, Second approval
lists `nina.patel` and `admin`. Self/repeat approval restrictions stay `false`,
so `admin` may decide both stages. The Farmer registry seeds the same shape, so
every registry approves the same way. These are example reviewer IDs; this
change creates no users or IAM grants.

Databases seeded before 28 October hold the six `.default` stages with
`mode=all`. `50_either_officer_or_admin.sql` moves exactly those stages, by id,
to `any-n`/1 in place; the insert-only rule file adds the `admin` rules. Policy
keys, stage ids, rule ids and the register bindings do not change, so open
tasks keep their policy.

This does not add automatic approval.
Reference workflow delivery uses the effective native policy without resolving
geographic candidates unless a policy explicitly requests geographic context.

New `.default` policy keys isolate these definitions from old geographic policy
versions. Only the extension-owned future-request bindings are reset, retaining
their IDs. Existing policies, stages, tasks, decisions, assignments and IAM/DP
grants are neither edited nor deleted. Existing open tasks retain their policy.

Farmer itself already inherits the native two-stage defaults. No upstream
OpenG2P source or chart dependency was changed. Chart/seed promotion gates are
separate and remain closed; this source change does not claim a live reset.

Restored databases also contain competing legacy bindings. The native resolver
uses a single result per scope, so these must be reconciled during the reset.
The registered extension migration creates `g2p_approval_binding_archive`.
Seeding snapshots original configurations before edits, resets future routing,
and retains the canonical binding ID for duplicate scopes. Retired metadata IDs
and complete row values remain in the archive for restoration through native
administration. Existing AWE policy/task rows are unchanged. No geographic IAM
or data-policy assignment is removed.

## Staff portal roles approve

A role on the staff portal client grants nothing in the approval workflow engine by
itself. AWE gives a stage's tasks only to the users its approver rules resolve, and
the staff portal shows **Approve** and **Reject** only on a task assigned to the
signed-in user. With only the named-officer rules above, a user given Data
Supervisor (or Intake Validator, or Data Validator) on
`livestock-registry-staff-portal` was never assigned a task and saw no buttons.

`awe_meta_data/70_staff_role_approvers.sql` adds AWE `role` rules
(`{"role": "<role>", "client": "livestock-registry-staff-portal"}`) following the
OpenG2P registry roles: the validator verifies, the Data Supervisor approves the
verified record.

| Policy | Stage 1 | Stage 2 |
| --- | --- | --- |
| `registry.change_request.livestock.default` | Data Validator | Data Supervisor |
| `registry.change_request.livestock-farmer.default` | Data Validator | Data Supervisor |
| `registry.intake_form.livestock.default` | Intake Validator | Data Supervisor |

AWE looks up the role's holders through Keycloak when the stage starts, with its
`awe-admin-resolver` service account (the OpenG2P AWE chart grants it `view-users`
and `view-clients`). The named officer and `admin` rules stay, and a stage still
completes on one decision. Giving a person the role is therefore enough: no seed
or AWE change is needed per user. Tasks already open keep the approvers they were
given when their stage started; a role granted later applies to stages that start
after it. A user who holds only Data Supervisor sees the buttons once stage 1 is
decided; a user who also holds the stage 1 role can decide both stages
(`forbid_repeat_approvers` is `false`).

## No approval outside a task

Core also exposes two staff calls that apply a change on one user's say-so,
without an approval task: `/intake-form-data/approve_intake_form_submission`
(`intakeSubmission:approve`, held by Intake Validator and Technical
Administrator) and `/change-requests/approve_change_request` plus
`/change-requests/approve_change_request_for_core_data`
(`changeRequest:approve`, held by Technical Administrator). The role catalog
is registered by the platform chart and is not changed here, so
`direct_approval.py` refuses both service calls for every caller, `admin`
included. Decisions made in an approval task are unaffected: the workflow
engine's signed decision reaches `approve_submission_with_session` and
`approve_change_request_from_awe_webhook`, which the guard does not touch.
`reject` calls and the verification calls stay available.
