"""Make a change request raised by the ingestion pipeline go through approval.

The platform's Celery worker (registry-platform 1.3.2), when it turns an UPDATE from the pipeline into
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
import importlib
import logging
import sys
from contextvars import ContextVar

from sqlalchemy import exists, select, update

_logger = logging.getLogger("livestock-pipeline-change-request")

# The sender whose signature the platform verified (Partner Management). A policy may test the two facts every
# approval request carries (the identity binding lists them in context_field_names); this code decides nothing by
# them. They are written here, on the server, from the change request itself, for every way a request is made:
# whatever a client put under these names in a payload is discarded.
FARMER_REGISTRY_PARTNER = "PARTNER_FARMER_REGISTRY"
FARMER_REGISTRY_SOURCE = "farmer-registry"
# Only Farmer notices are classified to this section.
IDENTITY_SECTION_ID = "livestock_farmer_identity_section_01"
REPLACED, WAITING = "Replaced by a newer notice", "Waiting for a pending change request"


def _take(item, key) -> None:
    """Remove a field from a change payload item."""
    if isinstance(item, dict):
        item.pop(key, None)
        return
    (getattr(item, "__pydantic_extra__", None) or {}).pop(key, None)
    getattr(item, "model_fields_set", set()).discard(key)


def drop_record_identifier(item) -> None:
    """A change never rewrites which record it is about. The answer's template carries functional_record_id
    for the ADD path (the Farmer's functional ID is its Farmer ID); on an UPDATE the section does not allow it."""
    _take(item, "functional_record_id")


def _use_in_place_of(extension, base) -> None:
    """Idempotent: one instance of the extension, at the position of the platform's own service, so
    get_component() on the platform class (and on the extension) finds it first."""
    from openg2p_fastapi_common.context import component_registry

    if extension in component_registry:
        component_registry.remove(extension)
    first = next((index for index, item in enumerate(component_registry) if isinstance(item, base)),
                 len(component_registry))
    component_registry.insert(first, extension)


def _extensions():
    """The two component classes, built when the platform is there (a no-op on a platform without them)."""
    from openg2p_registry_core.services import G2PAweIntegrationService
    from openg2p_registry_core.services.change_request_payload_utils import domain_fields_from_change_payload
    from openg2p_registry_core.services.g2p_change_request_worker_service import G2PChangeRequestWorkerService

    class ApprovalFactsAweIntegrationService(G2PAweIntegrationService):
        """Writes change_type and source of every approval request from the request itself, in every process.

        Whatever a client put under those names in a payload is discarded, so a staff edit can never claim to
        come from the Farmer Registry."""

        async def start_change_request_workflow(self, session, change_request, domain_fields, *args, **kwargs):
            source = (FARMER_REGISTRY_SOURCE
                      if getattr(change_request, "source_partner_id", None) == FARMER_REGISTRY_PARTNER
                      else "unverified")
            facts = {"change_type": "UPDATE" if getattr(change_request, "internal_record_id", None) else "ADD",
                     "source": source}
            cleaned = [{**{key: value for key, value in (item or {}).items() if key not in facts}, **facts}
                       for item in domain_fields or []]
            return await super().start_change_request_workflow(session, change_request, cleaned, *args, **kwargs)

    class PipelineChangeRequestWorkerService(G2PChangeRequestWorkerService):
        """A change request raised by the pipeline starts its approval workflow."""

        async def create_change_request(self, payload, session, source_partner_id=None, created_by=None,
                                        change_request_source=None):
            farmer = None
            if getattr(payload, "section_id", None) == IDENTITY_SECTION_ID:
                models = importlib.import_module("openg2p_registry_extensions.register_domain.models")
                farmer = await session.get(models.G2PRegisterFarmer, payload.internal_record_id)
            for item in payload.change_payload or []:
                drop_record_identifier(item)
                if farmer and farmer.record_status == "ARCHIVED":  # a notice never reactivates an archived farmer
                    _take(item, "record_status")
                    _take(item, "record_status_reason")
            change_request = await super().create_change_request(
                payload, session, source_partner_id, created_by, change_request_source)
            await G2PAweIntegrationService.get_component().start_change_request_workflow(
                session,
                change_request,
                [domain_fields_from_change_payload(item) for item in payload.change_payload or []],
                bearer_token=None,
                requester=created_by,
                skip_awe_when_token_missing=True,
            )
            return change_request

    return G2PAweIntegrationService, ApprovalFactsAweIntegrationService, \
        G2PChangeRequestWorkerService, PipelineChangeRequestWorkerService


def install_farmer_ingest() -> None:
    """A Farmer notice delivered again is stored once: the platform indexes the message ID and never looks it up."""
    from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException
    from openg2p_registry_core.models import DataModel, IncomingRawData, IncomingRawDataPayload
    from openg2p_registry_core.services import G2PIngestService
    from openg2p_registry_core.services.g2p_template_service import G2PTemplateService
    from sqlalchemy import func, or_, select

    from .register_domain.services.identifier_rules import FARMER_ID_PATTERN

    class RepeatedDelivery(Exception):
        def __init__(self, correlation_id, template_store_id):
            self.result = correlation_id, template_store_id

    def refuse(message):
        raise G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1], message=message)

    pending_delivery = ContextVar("farmer_pending_delivery", default=None)

    async def previous_delivery(model, data_model_id, partner, message_id, session):
        lock_key = f"farmer-ingest:{partner.partner_id}:{data_model_id}:{message_id}"
        # The platform uses this same transaction to insert and commit the raw row.
        # Concurrent deliveries wait here, then see the committed original.
        await session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(lock_key, 0))))
        earlier = await session.scalar(
            select(IncomingRawData.ingest_correlation_id)
            .join(IncomingRawDataPayload, IncomingRawDataPayload.ingest_id == IncomingRawData.ingest_id)
            .where(
                IncomingRawData.partner_id == partner.partner_id,
                IncomingRawData.data_model_id == data_model_id,
                # The second also finds a delivery stored before the key path used the event ID.
                or_(IncomingRawData.ingest_message_id == message_id,
                    IncomingRawDataPayload.raw_data_json[("body", "message", "payload", "event_id")]
                    .as_string() == message_id),
            )
            .order_by(IncomingRawData.receipt_date_time, IncomingRawData.ingest_id)
            .limit(1)
        )
        if earlier is not None:
            template_store_id = None
            if model.response_template_document_id:
                template_store_id = await G2PTemplateService.get_component().resolve_template_store_id(
                    session, model.response_template_document_id)
            return earlier, template_store_id
        return None

    class FarmerIngestService(G2PIngestService):
        async def ingest_data(self, *args, **kwargs):
            verify_signature = kwargs.get("verify_signature", False)
            verifier = kwargs.get("signature_verifier")
            context_token = pending_delivery.set(None)
            if verify_signature and verifier is not None:
                async def verify_then_check(partner_id, signature, payload):
                    await verifier(partner_id, signature, payload)
                    context = pending_delivery.get()
                    if context is None:
                        return
                    model, data_model_id, partner, message_id, session = context
                    repeated = await previous_delivery(model, data_model_id, partner, message_id, session)
                    if repeated is not None:
                        raise RepeatedDelivery(*repeated)

                kwargs["signature_verifier"] = verify_then_check
            try:
                return await super().ingest_data(*args, **kwargs)
            except RepeatedDelivery as delivery:
                return delivery.result
            finally:
                pending_delivery.reset(context_token)

        # Overrides a private platform method because the platform has no hook between receiving a
        # message and storing it. Remove this when the platform ignores a repeated message ID itself.
        async def _match_model_signature_pattern(self, data_model_id, ingest_data, session,
                                                 require_signature=False, **kwargs):
            match = await super()._match_model_signature_pattern(
                data_model_id, ingest_data, session, require_signature=require_signature, **kwargs)
            model = await session.get(DataModel, data_model_id)
            partner, _, notice, key_path = match
            if model.data_model_mnemonic != "FARMER_REGISTRY_FARMER_PROFILE_V1" or key_path.is_list:
                return match
            message_id = self._match_message_id_pattern(ingest_data, key_path)
            farmer_id = notice.get("farmer_id")
            # A notice with the farmer's details names the same farmer in them.
            profile = notice.get("farmer_reference")
            named = [farmer_id] if profile is None else [farmer_id, (profile or {}).get("farmer_id")]
            if any(not isinstance(value, str) or not FARMER_ID_PATTERN.fullmatch(value) for value in named):
                refuse("Farmer ID: enter FR- followed by exactly 10 digits, preserving leading zeroes")
            if len(set(named)) != 1 or not isinstance(message_id, str) or not message_id.strip():
                refuse("The Farmer notice must have an event ID and matching Farmer IDs.")

            if require_signature:
                pending_delivery.set((model, data_model_id, partner, message_id, session))
            else:
                repeated = await previous_delivery(model, data_model_id, partner, message_id, session)
                if repeated is not None:
                    raise RepeatedDelivery(*repeated)
            return match

    _use_in_place_of(FarmerIngestService(), G2PIngestService)


def _pending_request(record, section):
    request = importlib.import_module("openg2p_registry_core.models").G2PRegisterChangeRequest
    return exists().where(request.internal_record_id == record, request.section_id == section,
                          request.approval_status == "PENDING")


def release_waiting_notices(engine) -> None:
    """A waiting Farmer notice is due again once no change request for it is pending."""
    notice = importlib.import_module("openg2p_registry_core.models").IncomingClassifiedData
    with engine.begin() as connection:
        connection.execute(update(notice).values(ingestion_status="PENDING").where(
            notice.ingestion_status == "NOT_APPLICABLE", notice.ingestion_latest_error_code == WAITING,
            ~_pending_request(notice.internal_record_id, notice.section_id)))


def hold_farmer_notices() -> None:
    """A Farmer notice waits while a change request for the farmer is pending, and only the newest one is applied.

    The platform counts a refused notice as a failed try and gives it up after a few, and it has no hook before
    a notice is worked. A waiting notice leaves PENDING, so the beat's small batch is not filled with it.
    Remove this when the platform keeps a refused notice and applies notices in order."""
    # The beat imports the extension's tasks too, where loading the worker's app would replace the beat's.
    if "openg2p_registry_celery_worker.app" not in sys.modules:
        return
    core = importlib.import_module("openg2p_registry_core.models")
    Notice, Raw = core.IncomingClassifiedData, core.IncomingRawData
    # By name: the tasks package exports the Celery task under the module's name.
    worker = importlib.import_module("openg2p_registry_celery_worker.tasks.change_request_ingest_worker")
    process = worker._process_change_request_ingest_async

    async def held(ingest_id):
        try:
            async with worker._session_maker() as session, session.begin():
                notice = await session.get(Notice, ingest_id)
                if notice and notice.section_id == IDENTITY_SECTION_ID:
                    received = (await session.get(Raw, ingest_id)).receipt_date_time
                    newer = select(Notice.ingest_id).join(Raw, Raw.ingest_id == Notice.ingest_id).where(
                        Notice.internal_record_id == notice.internal_record_id,
                        Notice.section_id == notice.section_id, Raw.receipt_date_time > received,
                        Notice.ingestion_status != "FAILED", Notice.transformation_status != "FAILED")
                    replaced, waits = (await session.execute(select(
                        newer.exists(), _pending_request(notice.internal_record_id, notice.section_id)))).one()
                    if replaced or waits:
                        notice.ingestion_status, notice.ingestion_latest_error_code = (
                            ("FAILED", REPLACED) if replaced else ("NOT_APPLICABLE", WAITING))
                        return
        except Exception as error:  # recorded as the platform records its own, or the row stays PROCESSING
            await worker._mark_change_request_ingest_failure(ingest_id, str(error), worker._session_maker)
            raise
        await process(ingest_id)

    worker._process_change_request_ingest_async = held


def protect_approval_facts() -> bool:
    """Register the approval-facts service (every process: API start-up in app.py, and install() below)."""
    try:
        base, extension, _, _ = _extensions()
    except ImportError:
        return False
    existing = base.get_component()
    if type(existing).__name__ != extension.__name__:
        _use_in_place_of(extension(), base)
    return True


def install() -> bool:
    """The Celery worker: the section payload validator exists, and a pipeline change request is approved."""
    try:
        from openg2p_registry_core.services import G2PChangeRequestSectionPayloadService
        _, _, base, extension = _extensions()
    except ImportError:
        return False
    protect_approval_facts()
    if G2PChangeRequestSectionPayloadService.get_component() is None:
        G2PChangeRequestSectionPayloadService()
    if type(base.get_component()).__name__ != extension.__name__:
        _use_in_place_of(extension(), base)
        _logger.info("Pipeline change requests start their approval workflow")
    return True
