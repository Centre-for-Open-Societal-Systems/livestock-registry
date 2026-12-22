# Where our rules go in the OpenG2P pipeline

Checked against the OpenG2P 1.2.1 packages running on New Dev, 2026-12-15.

## The flow

```
message -> partner ingest API
  classify    seed data: which register, new record or update
  transform   Jinja template, plus the named enricher class
    new:      intake form -> finalize -> approval -> register
    update:   change request -> approval -> register
  publish     topic configuration + template -> WebSub
```

## Hooks a register domain service gets

| Hook | When the platform calls it |
|---|---|
| `validate_domain_attributes` | Every section save and change request. No database session |
| `validate_intake_parent_link` | Every save of a child register's intake row. Has a session |
| `validate_intake_submission` | Only when someone presses Validate. Not on submit, approval or ingestion |
| `pre_approve`, `post_approve` | Around change request approval |
| `post_ingest` | After an approved intake is written to the register |

There is no hook on intake submit or approval.

## Platform services this extension replaces

| Replacement | Why | Can it go? |
|---|---|---|
| `FarmerLinkIntakeService`: farmer check | Farmer ID must be a real farmer | Yes, to `validate_intake_parent_link` against the local Farmer register, once farmers arrive by notice |
| `FarmerLinkIntakeService`: required fields, direct approval block, Fayda Alias Number view, service token | Enforced on save, submit and approve | No hook on submit or approve. Stays |
| `FarmerLinkIntakeService`: `post_intake_upsert` | Act after a section is saved | No platform hook after a save. Stays |
| `GuardedChangeRequestService` | Approval only through the workflow | Stays |
| `ScopedAweProxyControllerService` | Each registry sees its own approval tasks | Not checked whether approval configuration can scope tasks |
| `ApprovalFactsAweIntegrationService` | Marks a change as signed by the Farmer Registry | Yes, with its policy: nothing configured here delivers a message the Farmer Registry signed |
| Repeated deliveries (`install_farmer_ingest`) | The platform stores a message again | No. Platform gap |
| `PipelineChangeRequestWorkerService` | The platform never starts approval for an ingested update | No. Not fixed in 1.3.2 either |
| History patches (`history_*`) | Record history fails to load without them | Platform bug. Stays until fixed upstream |
| `AttributeValueValidator` | Readable messages for invalid coded values | Only the wording is lost if removed |

## The farmer search

The search is the enrichment step of the pipeline (`G2PFarmerEnricherService`): a Farmer notice that names the
farmer only gets the details there, and Submit sends such a notice for a farmer this registry does not hold.
Intake, template, form and approval are the platform's. The alternative, the Farmer Registry publishing every
approved farmer's profile, depends on, in this order:

1. The ministry accepts the farmer profile notice, and publishing and subscriptions on the
   hub are limited. The notice is not consent-checked or signed by the Farmer Registry.
2. The notice is switched on in the Farmer Registry and received here.
3. Existing farmers are loaded once with file import.

## To ask OpenG2P for

- Start approval for a change request raised by ingestion, and create the section payload
  validator in the Celery worker.
- A validation hook on intake submit and approval.
- A database session in `validate_domain_attributes`.
