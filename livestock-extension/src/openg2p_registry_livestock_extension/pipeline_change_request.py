"""Make a change request raised by the ingestion pipeline go through approval.

The platform's Celery worker (registry-platform 1.2.2-rc.625), when it turns an UPDATE from the pipeline into
a change request, has two gaps that this module closes for the Celery worker only:

* it never creates the section payload validator that creating the request calls, so every pipeline
  change request fails with "'NoneType' object has no attribute 'validate'";
* it creates the request but never starts its approval workflow, so the request waits for ever. Here the
  workflow is started with the service token, the same call a staff-created request makes, so the
  policy bound to the section (awe_policy_configurations) decides how many levels of approval it needs,
  including none. The request carries two facts for that policy: change_type, and source, which is
  "farmer-registry" only when the message was signed by the Farmer Registry's own key.

Remove it when the platform does both itself.
"""
import logging

_logger = logging.getLogger("livestock-pipeline-change-request")

# The sender whose signature the platform verified (Partner Management). A policy may test the two facts the
# request carries (the identity binding lists them in context_field_names); this code decides nothing by them.
FARMER_REGISTRY_PARTNER = "PARTNER_FARMER_REGISTRY"
FARMER_REGISTRY_SOURCE = "farmer-registry"


def install() -> bool:
    try:
        from openg2p_registry_core.services import G2PAweIntegrationService, G2PChangeRequestSectionPayloadService
        from openg2p_registry_core.services.change_request_payload_utils import domain_fields_from_change_payload
        from openg2p_registry_core.services.g2p_change_request_worker_service import G2PChangeRequestWorkerService
    except ImportError:
        return False
    if getattr(G2PChangeRequestWorkerService.create_change_request, "_livestock_starts_approval", False):
        return True
    if G2PChangeRequestSectionPayloadService.get_component() is None:
        G2PChangeRequestSectionPayloadService()
    create = G2PChangeRequestWorkerService.create_change_request

    async def create_change_request(self, payload, session, source_partner_id=None, created_by=None,
                                    change_request_source=None):
        change_request = await create(self, payload, session, source_partner_id, created_by, change_request_source)
        source = FARMER_REGISTRY_SOURCE if source_partner_id == FARMER_REGISTRY_PARTNER else "unverified"
        facts = {"change_type": "UPDATE", "source": source}
        await G2PAweIntegrationService.get_component().start_change_request_workflow(
            session,
            change_request,
            [{**domain_fields_from_change_payload(item), **facts} for item in payload.change_payload or []],
            bearer_token=None,
            requester=created_by,
            skip_awe_when_token_missing=True,
        )
        return change_request

    create_change_request._livestock_starts_approval = True
    G2PChangeRequestWorkerService.create_change_request = create_change_request
    _logger.info("Pipeline change requests start their approval workflow")
    return True
