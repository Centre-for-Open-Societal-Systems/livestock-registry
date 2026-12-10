# Farmer from the Farmer Registry (asynchronous search)

How a Farmer reaches this registry from the Farmer Registry. Almost all of it is OpenG2P's own pipeline and
configuration. (`docs/refactor/FARMER-LOOKUP.md` covers the lookup identity and keys.)

```
Submit (Livestock)       Farmer Registry                 Livestock connector / pipeline
 Farmer not here? ──signed DCI search──▶ /dci/async/search (ACK)
                                          answer, signed, to topic
                                          farmer-registry.search-response.livestock.v1 ──▶ WebSub receiver
                                                          ──▶ /partner/ingest_data (signature checked
                                                              against PARTNER_FARMER_REGISTRY)
                                  classify ─ no Farmer row ─▶ ADD    ─▶ Farmer intake form ─▶ approval ─▶ Farmer register
                                           └ Farmer row ────▶ UPDATE ─▶ change request (identity) ─▶ approval ─▶ Farmer register
```

* **New farmer: an intake (form submission).** The ADD fills the two Farmer sections (identity, location) from
  `templates/livestock_farmer_search_response_intake.j2` (seed `meta_data/zz-oan/96a_farmer_from_registry_search.sql`).
* **Farmer already here: a change request** for the identity section, one request per message (seed `96b`). An
  UPDATE of a known record is always a change request in the pipeline.
* **Approval is configuration** (`awe_meta_data/70_farmer_from_registry_auto_approve.sql`).
  * A new farmer arrives through a form only the pipeline fills, so its intake binding is an auto-approve policy
    (one stage whose `skip_if` is always true; the workflow engine approves without a task).
  * An update is a change request on the identity section, whose binding is shared with staff edits. Its policy
    (`registry.change_request.livestock-farmer.verified-update-skips-review`) has the two officer stages, each
    skipped only when `change_type` is `UPDATE` and `source` is `farmer-registry`. The pipeline sets `source` to
    `farmer-registry` only when the message was signed by the Farmer Registry's own key (partner
    `PARTNER_FARMER_REGISTRY`); a staff edit, or a notice the connector signed itself, still goes to two people.
  * The levels are the ministry's: edit that policy's stages in the AWE editor (a stage without `skip_if` is
    always required), point the binding at `registry.change_request.livestock-farmer.default`, or at any policy it builds.
* **Submit.** With `REGISTRY_FARMER_REFERENCE_ASYNC_SEARCH_URL` set, a Livestock record whose Farmer is not in the
  Farmer register asks the Farmer Registry for it (`farmer_reference/request.py`) and is refused with "Submit again
  in a minute"; once the answer has added the Farmer, Submit goes through. Unset, behaviour is unchanged. Validate no
  longer looks the Farmer up (the synchronous existence check was removed): a Farmer ID the Farmer Registry does not
  know is asked for at Submit and never arrives.

## The Farmer's own change notice

On every approved farmer change the Farmer Registry can also publish `farmer-registry.farmer-profile.v1`: the
farmer id and the same `farmer_reference` block as the search answer. The Livestock connector receiver wraps and
signs it and the pipeline treats it like the search answer (seed `96c`). It is seeded **inactive** in the Farmer
Registry: it is not consent-checked per request, and the Farmer does not sign it, so its update arrives with source
`unverified` and goes to the two officer stages. Enable it only after hub subscriptions and publishing are limited,
and the ministry has accepted the exposure.

## Deployed by

| What | Where |
|---|---|
| Farmer topic `farmer-registry.search-response.livestock.v1` (PARTNER) and the profile topic | farmer-registry `50_outgestion.sql` |
| Partner `PARTNER_FARMER_REGISTRY` and its key | oan-helm `environments/*/values/commons-partners.yaml` |
| WebSub receivers (search answer: `sign_registry_payload: false`; profile notice: `true`) | `ci/connector/definitions.{newdev,staging}.yaml` |
| `REGISTRY_FARMER_REFERENCE_ASYNC_SEARCH_URL` | oan-helm `environments/*/values/livestock.yaml` |
| Seeds, template, policies | this package |

Consent: the Livestock partner's Consent Manager policy must allow the subject type `farmer_id`.

## Platform gaps worked around (registry-platform 1.2.2-rc.625)

`pipeline_change_request.py`: the Celery worker lacks the section payload validator and never starts the approval
workflow of a pipeline change request. Both are added for the Celery worker only (a no-op on an older platform;
this repository still pins rc.614). Remove when the platform does them.
