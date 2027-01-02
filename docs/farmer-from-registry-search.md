# Farmer from the Farmer Registry

How a Farmer reaches this registry from the Farmer Registry. Almost all of it is OpenG2P's own pipeline and
configuration. (`docs/refactor/FARMER-LOOKUP.md` covers the lookup identity and keys.)

```
Submit (Livestock)                  Livestock pipeline                             Farmer Registry
 Farmer not here? ── notice: Farmer ID ──▶ classify
                     (platform ingest)      enricher ──── signed, consented DCI search ──▶ /dci/sync/search
                                            enricher ◀─── signed answer (verified) ───────┘
                              ─ no Farmer row ─▶ ADD    ─▶ Farmer intake form ─▶ approval ─▶ Farmer register
                              └ Farmer row ────▶ UPDATE ─▶ change request (identity) ─▶ approval ─▶ Farmer register
```

* **The notice** is `farmer-registry.farmer-profile.changed.v1` with `farmer_id` and `event_id`, ingested with the
  platform's ingest service (data model `FARMER_REGISTRY_FARMER_PROFILE_V1`, sender
  `REGISTRY_FARMER_REFERENCE_SENDER_ID`). A notice that names the farmer only gets the details from
  `G2PFarmerEnricherService` (`ingestion_pipeline/enricher_services`); one that carries `farmer_reference` is
  passed through. The Farmer Registry's own notice of that name is accepted the same way, but no connector
  receiver subscribes to its topic here: subscribing would add every farmer the Farmer Registry approves or changes.
* **New farmer: an intake (form submission).** The ADD fills the two Farmer sections (identity, location) from
  `templates/livestock_farmer_search_response_intake.j2`.
  The identity section also carries the Farmer Registry's estimated age when the answer includes it; a birth date without age clears an old age.
* **Farmer already here: a change request** for the identity section, one request per notice (seed `96b`).
* **A repeated notice is stored once** (`pipeline_change_request.py`), by its event ID. The notice Submit sends
  has one event ID per farmer and five minutes.
* **Approval is configuration** (`awe_meta_data/70_farmer_from_registry_auto_approve.sql`).
  * A new farmer arrives through a form only the pipeline fills, so its intake binding is an auto-approve policy
    (one stage whose `skip_if` is always true; the workflow engine approves without a task).
  * An update is a change request on the identity section, whose binding is shared with staff edits. Its policy
    (`registry.change_request.livestock-farmer.verified-update-skips-review`) has the two officer stages, each
    skipped only when `change_type` is `UPDATE` and `source` is `farmer-registry`. The pipeline sets `source` to
    `farmer-registry` only when the message was signed by the Farmer Registry's own key (partner
    `PARTNER_FARMER_REGISTRY`). No receiver configured here delivers such a message now, so updates go to two people.
  * The levels are the ministry's: edit that policy's stages in the AWE editor (a stage without `skip_if` is
    always required), point the binding at `registry.change_request.livestock-farmer.default`, or at any policy it builds.
* **Submit, then approval.** A Livestock record whose Farmer is not in the Farmer register is submitted as usual,
  and Submit sends the notice when `REGISTRY_FARMER_REFERENCE_DCI_URL` is set. The approval is refused until the
  Farmer has been added: the decision call is stopped before the workflow engine records it, and each attempt sends
  the notice again (`awe_proxy.py`). Rejecting never waits. With the setting unset, such a record can be submitted
  but not approved. A Fayda Alias Number that is not the Farmer's own is refused at Submit, or at approval when the Farmer
  arrives later. When the Farmer Registry has no approved farmer with that Farmer ID, the approver is told so and no
  further notice is sent: the approver rejects the intake, or approves it once the farmer is approved there.
  An empty Fayda Alias Number is filled at Submit and at approval from the Farmer here, so that a search by it finds
  the record.
* **Intake auto-approve (accepted tradeoff).** The pipeline-only Farmer intake form is bound to a policy that
  approves without a task. What guards it is that no human can use that form, and that the details come from the
  Farmer Registry's signed, consented answer or from a notice signed by a registered partner.

## The Farmer's own change notice

On every approved farmer change the Farmer Registry can also publish `farmer-registry.farmer-profile.v1`: the
farmer id and the same `farmer_reference` block as the search answer. The Livestock connector receiver wraps and
signs it and the pipeline treats it as above, without searching. It is seeded **inactive** in the Farmer
Registry: it is not consent-checked per request, and the Farmer does not sign it, so its update arrives with source
`unverified` and goes to the two officer stages. Enable it only after hub subscriptions and publishing are limited,
and the ministry has accepted the exposure.

## Active and inactive farmers

The Farmer's profile notice (and the search answer) carry `record_status`.

* **Farmer here.** The status and reason are part of the identity change request, under its approval policy; the
  identity section shows both read-only. Once approved, the farmer's active Livestock records carry the reason
  `Farmer inactive in the Farmer Registry`, which is removed again on reactivation, as is the Farmer's own reason.
  No record is closed or hidden. A notice never changes the status of an Archived farmer.
* **Farmer not here.** An inactive farmer is added as Inactive.
* **Refused for an inactive farmer:** Submit of an intake (web, ODK, File Import, partner), its approval, and a change
  request that adds a row (animal or event) to the farmer's Livestock record. Changes to existing rows are accepted.
  When the Farmer is not here, Submit and approval ask the Farmer Registry; if it cannot answer, Submit goes on and
  approval waits.
* **Limit.** The status follows notices only. The Farmer Registry publishes the profile notice only when that topic
  is switched on, and sends it again only when the farmer is next approved there.
* **Waiting.** While a change request on the farmer's identity section is pending, a notice for that farmer is set
  aside (ingestion status `NOT_APPLICABLE`, `Waiting for a pending change request`) without using up a try, so it
  does not hold back other messages. Once the request is approved or rejected it is due again within a minute. Only
  the newest notice is applied; an older one is marked `FAILED` with `Replaced by a newer notice`.
* **Limit.** Only `ACTIVE` and `INACTIVE` are taken from a notice. A newer notice without one of these, such as an
  `ARCHIVED` one, replaces an older notice that is still waiting, and that notice's status is then not applied.

## Deployed by

| What | Where |
|---|---|
| Profile notice topic | farmer-registry `50_outgestion.sql` |
| WebSub receiver (profile notice: `sign_registry_payload: true`) | `ci/connector/definitions.{newdev,staging}.yaml` |
| `REGISTRY_FARMER_REFERENCE_*` (staff API, partner API, celery worker and beat) | oan-helm `environments/*/values/livestock.yaml` |
| Seeds, template, policies | this package |

Consent: the Livestock partner's Consent Manager policy must allow the subject type `farmer_id`.

## Platform gaps worked around (registry-platform 1.2.2-rc.625)

`pipeline_change_request.py`: the Celery worker lacks the section payload validator and never starts the approval
workflow of a pipeline change request; both are added for the Celery worker only (a no-op on an older platform).
The platform also stores every delivery of a message again. Remove each when the platform does it.
