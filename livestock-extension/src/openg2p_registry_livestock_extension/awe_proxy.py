"""Who may approve what, and when: the intake rules, the Farmer an intake waits for, and the scoped approval tasks.

A Livestock record names its farmer by Farmer ID. A farmer not in this registry's Farmer register yet is asked
for by sending this registry's own pipeline a Farmer notice that names the farmer only; the pipeline fetches the
details (ingestion_pipeline/enricher_services) and adds the Farmer. The intake is submitted, and approval waits
(docs/farmer-from-registry-search.md).
"""
import asyncio
import logging
import time
from importlib import import_module
from pathlib import Path
from uuid import uuid4

from openg2p_fastapi_common.context import component_registry, get_async_session_maker
from openg2p_registry_core.controller_services import G2PAweProxyControllerService
from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException
from openg2p_registry_core.helpers import AWEClientError, AweHelper
from openg2p_registry_core.services import G2PIngestService
from openg2p_registry_core.services.g2p_register_change_request_service import G2PRegisterChangeRequestService
from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService
from sqlalchemy import select, text

from .awe_task_scope import ScopedAweTasksMixin
from .direct_approval import DirectApprovalClosed
from .fayda_id_view import FaydaIdMixin
from .ingestion_pipeline.enricher_services.g2p_livestock_enricher_services import (
    FarmerSearchError,
    canonical,
    search_farmer,
    setting,
    sign,
)
from .intake_upsert_hook import IntakeUpsertHook
from .register_domain.services.identifier_rules import FARMER_ID_PATTERN
from .required_intake import RequiredFieldsMixin

_logger = logging.getLogger("oan-awe-task-scope")

CHANGE_REQUEST_ARTIFACT = "registry.change_request"
LINKED_REGISTERS = {"Livestock"}
_ROW_SENTENCE = ("This intake must have exactly one Livestock record with a Farmer ID. "
                 "Nothing was submitted; check the intake and try again")
_INACTIVE_SENTENCE = ("This farmer is inactive in the Farmer Registry. "
                      "New livestock records and events cannot be added for an inactive farmer")
_ABSENT_SENTENCE = ("No approved farmer with this Farmer ID is in the Farmer Registry. Check the Farmer ID. "
                    "Reject this intake, or approve it once the farmer is approved there")


def domain_models():
    """The extension's register models, resolved as the platform resolves the domain extension."""
    return import_module("openg2p_registry_extensions.register_domain.models")


def _refusal(message):
    return G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1], message=message)


async def send_farmer_notice(farmer_id: str) -> None:
    """Send this registry's pipeline the notice that names the farmer only, through the platform's ingest.

    Repeats within five minutes are one delivery. A failure is logged: Submit goes on, and the next
    approval attempt sends it again."""
    try:
        payload = {"event_type": "farmer-registry.farmer-profile.changed.v1", "farmer_id": farmer_id,
                   "event_id": f"livestock:{farmer_id}:{int(time.time() // 300)}"}
        header = {"sender_id": setting("SENDER_ID"), "message_id": uuid4().hex, "signature": sign(canonical(payload))}
        service = G2PIngestService.get_component() or G2PIngestService()
        await service.ingest_data("FARMER_REGISTRY_FARMER_PROFILE_V1",
                                  {"body": {"header": header, "message": {"payload": payload}}})
    except Exception as error:  # noqa: BLE001
        _logger.warning("Farmer notice was not sent: %s", type(error).__name__)


async def local_farmer(session, farmer_id: str):
    """(Fayda FAN, Fayda FIN, status) of the Farmer with this Farmer ID in this registry, or None."""
    farmer = domain_models().G2PRegisterFarmer
    return (await session.execute(select(farmer.fayda_fan_id, farmer.fayda_fin, farmer.record_status).where(
        farmer.functional_record_id == farmer_id, farmer.record_status.in_(("ACTIVE", "INACTIVE")))
        .order_by(farmer.record_status).limit(1))).first()


async def farmer_gate(session, farmer_id: str, fan: str | None = None, fin: str | None = None) -> str | None:
    """The sentence that stops approval, or None when the Farmer is here, active, and its Fayda Alias Number is
    not another's.

    A Farmer not here is asked for, when the Farmer Registry connection is configured and it has the Farmer."""
    local = await local_farmer(session, farmer_id)
    if local is None:
        if not setting("DCI_URL"):
            return (f"The farmer {farmer_id} is not in this registry and fetching farmers from the Farmer Registry "
                    "is not switched on")
        try:
            if (await asyncio.to_thread(search_farmer, farmer_id))["record_status"] == "INACTIVE":
                return _INACTIVE_SENTENCE
        except FarmerSearchError as error:  # without an answer nothing is refused: approval still waits
            if error.absent:
                return _ABSENT_SENTENCE
        await send_farmer_notice(farmer_id)
        return f"The farmer {farmer_id} is being added from the Farmer Registry. Approve again in five minutes"
    if local[2] == "INACTIVE":
        return _INACTIVE_SENTENCE
    for declared, stored in zip((fan, fin), local):
        declared, stored = ("".join(str(value or "").split()) for value in (declared, stored))
        if declared and stored and declared != stored:
            return f"The Fayda Alias Number entered does not belong to farmer {farmer_id}"
    return None


class FarmerLinkIntakeService(FaydaIdMixin, RequiredFieldsMixin, IntakeUpsertHook, DirectApprovalClosed,
                              G2PIntakeFormDataService):
    # The mixins are the intake rules every channel shares (fayda_id_view.py,
    # required_intake.py, intake_upsert_hook.py, direct_approval.py).

    async def _linked_rows(self, submission_id, session):
        """None for a register that is not checked; else the submission's intake rows, however many."""
        submission = await self._get_submission_or_error(submission_id, session)
        definition = await self._get_register_definition(submission.register_id, session)
        if definition.register_mnemonic not in LINKED_REGISTERS:
            return None
        root = getattr(domain_models(), "G2PIntakeForm" + definition.register_mnemonic)
        return list((await session.execute(select(root).where(root.submission_id == submission_id))).scalars().all())

    async def validate_submission_for_approval_with_session(self, submission_id, session):
        """Validate reports a wrong number of Livestock rows; a blank Farmer ID is left to the required-field check."""
        result = await super().validate_submission_for_approval_with_session(submission_id, session)
        rows = None if result.issues else await self._linked_rows(submission_id, session)
        if rows is not None and len(rows) != 1:
            from openg2p_registry_core.schemas.intake_form import IntakeSubmissionValidationIssue

            result.issues.append(IntakeSubmissionValidationIssue(
                code="LIVESTOCK_INTAKE_ROW_REQUIRED", message=_ROW_SENTENCE + "."))
            result.is_valid = False
        return result

    async def approval_hold(self, submission_id, session):
        """Why this intake cannot be approved yet, or None. A Farmer that is still not here is asked for again."""
        rows = await self._linked_rows(submission_id, session)
        if rows is None:
            return None
        if len(rows) != 1:
            return _ROW_SENTENCE
        row = rows[0]
        return await farmer_gate(session, row.farmer_id, row.fayda_fan_id, row.fayda_fin)

    async def approve_submission_with_session(self, submission_id, session, approved_by=None):
        # The workflow engine's decision; the decision call is refused earlier (below).
        held = await self.approval_hold(submission_id, session)
        if held:
            raise _refusal(held)
        for row in await self._linked_rows(submission_id, session) or ():
            await self._fill_farmer_fan(row, session)
        return await super().approve_submission_with_session(submission_id, session, approved_by)

    @staticmethod
    async def _fill_farmer_fan(row, session):
        """A record entered without the FAN takes it from the Farmer here, so a search by FAN finds the record."""
        local = await local_farmer(session, row.farmer_id)
        if local and local[0] and not row.fayda_fan_id:
            row.fayda_fan_id = local[0]

    async def finalize_submission_with_session(self, submission_id, session, finalized_by=None,
                                                bearer_token=None, requester_sub=None):
        # An incomplete intake is refused before the Farmer Registry is asked.
        await self.ensure_complete_on_finalize(submission_id, session)
        rows = await self._linked_rows(submission_id, session)
        if rows is not None:
            # Fail closed: exactly one row, and a Farmer ID that is valid (a blank one is a refusal).
            if len(rows) != 1:
                raise _refusal(_ROW_SENTENCE)
            row = rows[0]
            farmer_id = str(row.farmer_id or "").strip()
            if not FARMER_ID_PATTERN.fullmatch(farmer_id):
                raise _refusal("Farmer ID: enter FR- followed by exactly 10 digits, preserving leading zeroes"
                               if farmer_id else
                               "Farmer ID: enter the farmer's Farmer Registry ID (FR- followed by 10 digits)")
            row.farmer_id = farmer_id  # the link
            # A Farmer not here yet is asked for now and the intake is submitted; approval waits (approval_hold).
            held = await farmer_gate(session, farmer_id, row.fayda_fan_id, row.fayda_fin)
            if held and (held == _INACTIVE_SENTENCE or await local_farmer(session, farmer_id) is not None):
                raise _refusal(held)
            if held == _ABSENT_SENTENCE:
                await send_farmer_notice(farmer_id)
            await self._fill_farmer_fan(row, session)
            await session.flush()
        if not bearer_token:
            # Ingestion workers have no human bearer; the registry's own service client submits the normal
            # intake policy (service_bearer.py).
            from .service_bearer import service_bearer

            bearer_token = await service_bearer()
        return await super().finalize_submission_with_session(submission_id, session, finalized_by,
            bearer_token=bearer_token, requester_sub=requester_sub, required_checked=True)


class GuardedChangeRequestService(DirectApprovalClosed, G2PRegisterChangeRequestService):
    """A change request is approved only through its workflow, and adds nothing for an inactive farmer."""

    async def validate_change_request_creation(self, payload, register_definition, section,
                                               section_register_definition, session):
        await super().validate_change_request_creation(
            payload, register_definition, section, section_register_definition, session)
        if (register_definition.register_mnemonic not in LINKED_REGISTERS
                or not any(item.edit_action == "ADD" for item in payload.change_payload or [])):
            return
        record = await session.get(domain_models().G2PRegisterLivestock, payload.internal_record_id)
        local = record and await local_farmer(session, record.farmer_id)
        if local and local[2] == "INACTIVE":
            raise _refusal(_INACTIVE_SENTENCE)


def install_intake_services():
    """The API and the ingest worker save and submit intakes through the same rules."""
    for extension, base in ((FarmerLinkIntakeService, G2PIntakeFormDataService),
                            (GuardedChangeRequestService, G2PRegisterChangeRequestService)):
        instance = next((item for item in component_registry if isinstance(item, extension)), None) or extension()
        if instance in component_registry:
            component_registry.remove(instance)
        first = next((index for index, item in enumerate(component_registry) if isinstance(item, base)), len(component_registry))
        component_registry.insert(first, instance)


class ScopedAweProxyControllerService(ScopedAweTasksMixin, G2PAweProxyControllerService):
    scope_package_dir = Path(__file__).resolve().parent

    async def _refuse_intake_without_farmer(self, submission_id):
        """An intake waits for its Farmer: refused before the engine records an approval the registry cannot apply."""
        async with get_async_session_maker()() as session:
            held = await G2PIntakeFormDataService.get_component().approval_hold(submission_id, session)
        if held:
            raise _refusal(held)

    async def submit_task_decision(self, payload, *, bearer_token):
        if payload.action == "approve" and payload.artifact_type == "registry.intake_form":
            await self._refuse_intake_without_farmer(payload.artifact_id)
        # The approver's role for the audit log (audit_roles.py). Recorded before the
        # decision is sent: AWE may call the decision webhook, which writes the audit
        # lines, before it answers this request.
        if payload.action == "approve" and payload.artifact_type == CHANGE_REQUEST_ARTIFACT:
            from . import audit_roles

            await audit_roles.record_decision_roles(payload.artifact_id, bearer_token)
        return await super().submit_task_decision(payload, bearer_token=bearer_token)

    def _awe_helper(self):
        return AweHelper.get_component()

    async def _call_awe(self, call):
        try:
            return await call
        except AWEClientError as exc:
            raise self._wrap_awe_error(exc) from exc

    async def _configured_policy_keys(self):
        try:
            async with get_async_session_maker()() as session:
                rows = await session.execute(text(
                    "SELECT DISTINCT policy_key FROM g2p_registry_awe_policy_configurations "
                    "WHERE policy_key IS NOT NULL"))
                return [row[0] for row in rows]
        except Exception as exc:
            _logger.warning("Cannot read configured approval policies: %s", exc)
            return ()


def install():
    """Idempotent: one instance, at the platform service's position."""
    extension = next(
        (item for item in component_registry if isinstance(item, ScopedAweProxyControllerService)),
        None,
    ) or ScopedAweProxyControllerService()
    if extension in component_registry:
        component_registry.remove(extension)
    first = next(
        (index for index, item in enumerate(component_registry)
         if isinstance(item, G2PAweProxyControllerService)),
        len(component_registry),
    )
    component_registry.insert(first, extension)
