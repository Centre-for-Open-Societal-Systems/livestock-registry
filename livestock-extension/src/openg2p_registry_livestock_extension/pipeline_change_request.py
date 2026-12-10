"""Make a change request raised by the ingestion pipeline go through approval.

The platform's Celery worker (registry-platform 1.2.2-rc.625), when it turns an UPDATE from the pipeline into
a change request, has two gaps that this module closes for the Celery worker only:

* it never creates the section payload validator that creating the request calls, so every pipeline
  change request fails with "'NoneType' object has no attribute 'validate'";
* it creates the request but never starts its approval workflow, so the request waits for ever. Here the
  workflow is started with the service token, the same call a staff-created request makes, so the
  policy bound to the section (awe_policy_configurations) decides how many levels of approval it needs,
  including none. Every approval request (this one and a staff-made one) carries two facts for that policy,
  set from the request and never from its payload: change_type, and source, which is "farmer-registry" only
  when the request came from the Farmer Registry's own signed message (source_partner_id).

Remove it when the platform does both itself.
"""
import logging

_logger = logging.getLogger("livestock-pipeline-change-request")

# The sender whose signature the platform verified (Partner Management). A policy may test the two facts every
# approval request carries (the identity binding lists them in context_field_names); this code decides nothing by
# them. They are written here, on the server, from the change request itself, for every way a request is made:
# whatever a client put under these names in a payload is discarded.
FARMER_REGISTRY_PARTNER = "PARTNER_FARMER_REGISTRY"
FARMER_REGISTRY_SOURCE = "farmer-registry"


def drop_record_identifier(item) -> None:
    """A change never rewrites which record it is about. The answer's template carries functional_record_id
    for the ADD path (the Farmer's functional ID is its Farmer ID); on an UPDATE the section does not allow it."""
    if isinstance(item, dict):
        item.pop("functional_record_id", None)
        return
    (getattr(item, "__pydantic_extra__", None) or {}).pop("functional_record_id", None)
    getattr(item, "model_fields_set", set()).discard("functional_record_id")


def protect_approval_facts() -> bool:
    """Write change_type and source of every approval request from the request itself (every process).

    Whatever a client put under those names in a payload is discarded, so a staff edit can never claim to come
    from the Farmer Registry. Called at API start-up (app.py) and by install() in the Celery worker."""
    try:
        from openg2p_registry_core.services import G2PAweIntegrationService
    except ImportError:
        return False
    start = G2PAweIntegrationService.start_change_request_workflow
    if getattr(start, "_livestock_facts", False):
        return True

    async def start_change_request_workflow(self, session, change_request, domain_fields, *args, **kwargs):
        source = FARMER_REGISTRY_SOURCE if getattr(change_request, "source_partner_id", None) == FARMER_REGISTRY_PARTNER \
            else "unverified"
        facts = {"change_type": "UPDATE" if getattr(change_request, "internal_record_id", None) else "ADD", "source": source}
        cleaned = [{**{key: value for key, value in (item or {}).items() if key not in facts}, **facts}
                   for item in domain_fields or []]
        return await start(self, session, change_request, cleaned, *args, **kwargs)

    start_change_request_workflow._livestock_facts = True
    G2PAweIntegrationService.start_change_request_workflow = start_change_request_workflow
    return True


def install() -> bool:
    try:
        from openg2p_registry_core.services import G2PAweIntegrationService, G2PChangeRequestSectionPayloadService
        from openg2p_registry_core.services.change_request_payload_utils import domain_fields_from_change_payload
        from openg2p_registry_core.services.g2p_change_request_worker_service import G2PChangeRequestWorkerService
    except ImportError:
        return False
    protect_approval_facts()
    if getattr(G2PChangeRequestWorkerService.create_change_request, "_livestock_starts_approval", False):
        return True
    if G2PChangeRequestSectionPayloadService.get_component() is None:
        G2PChangeRequestSectionPayloadService()
    create = G2PChangeRequestWorkerService.create_change_request

    async def create_change_request(self, payload, session, source_partner_id=None, created_by=None,
                                    change_request_source=None):
        for item in payload.change_payload or []:
            drop_record_identifier(item)
        change_request = await create(self, payload, session, source_partner_id, created_by, change_request_source)
        await G2PAweIntegrationService.get_component().start_change_request_workflow(
            session,
            change_request,
            [domain_fields_from_change_payload(item) for item in payload.change_payload or []],
            bearer_token=None,
            requester=created_by,
            skip_awe_when_token_missing=True,
        )
        return change_request

    create_change_request._livestock_starts_approval = True
    G2PChangeRequestWorkerService.create_change_request = create_change_request
    _logger.info("Pipeline change requests start their approval workflow")
    return True
