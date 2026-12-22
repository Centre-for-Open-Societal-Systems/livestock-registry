"""Check the farmer named on a Livestock intake, and link the intake to it.

The livestock registry (a) links the intake to its farmer by Farmer ID (the Fayda Alias Number is optional),
storing the normalized IDs at Submit, and (b) when that farmer is not in this registry's Farmer
register yet, asks the Farmer Registry for it (request.py) and stops Submit until the answer has
added the farmer through the platform's pipeline (docs/farmer-from-registry-search.md); with that switched
off a farmer that is not in the register is refused, and a Fayda Alias Number that is not the farmer's own is refused.
"""
from importlib import import_module

from sqlalchemy import select
from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException
from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService

from ..direct_approval import DirectApprovalClosed
from ..fayda_id_view import FaydaIdMixin
from ..intake_upsert_hook import IntakeUpsertHook
from ..required_intake import RequiredFieldsMixin
from .messages import explain
from .profile import FarmerReferenceError, IDENTITY_FIELDS, intake_identity
from .request import farmer_gate, local_farmer

LINKED_REGISTERS = {"Livestock"}
_ROW_SENTENCE = ("This intake must have exactly one Livestock record with a Farmer ID. "
                 "Nothing was submitted; check the intake and try again")


def domain_models():
    """The extension's register models, resolved as the platform resolves the domain extension."""
    return import_module("openg2p_registry_extensions.register_domain.models")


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
        problem = ("LIVESTOCK_INTAKE_ROW_REQUIRED", _ROW_SENTENCE) if rows is not None and len(rows) != 1 else None
        if problem:
            from openg2p_registry_core.schemas.intake_form import IntakeSubmissionValidationIssue
            from ..required_fields import join_sentences

            result.issues.append(IntakeSubmissionValidationIssue(code=problem[0], message=join_sentences([problem[1]])))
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
        # The workflow engine's decision; the decision call is refused earlier (awe_proxy.py).
        held = await self.approval_hold(submission_id, session)
        if held:
            raise G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1], message=held)
        return await super().approve_submission_with_session(submission_id, session, approved_by)

    async def finalize_submission_with_session(self, submission_id, session, finalized_by=None,
                                                bearer_token=None, requester_sub=None):
        # An incomplete intake is refused before the Farmer Registry is asked.
        await self.ensure_complete_on_finalize(submission_id, session)
        rows = await self._linked_rows(submission_id, session)
        if rows is not None:
            # Fail closed: exactly one row, and a Farmer ID that is valid (a blank one is a refusal).
            if len(rows) != 1:
                raise G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1], message=_ROW_SENTENCE)
            row = rows[0]
            try:
                normalized = intake_identity(_identity(row))
                if not normalized.get("farmer_id"):
                    raise FarmerReferenceError("FARMER_REFERENCE_FARMER_ID_REQUIRED")
            except FarmerReferenceError as error:
                raise G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1],
                                           message=explain(str(error), _identity(row))) from None
            # The link: the normalized IDs.
            for field, value in normalized.items():
                setattr(row, field, value)
            await session.flush()
            # A Farmer not here yet is asked for now and the intake is submitted; approval waits (approval_hold).
            held = await farmer_gate(session, normalized["farmer_id"], normalized.get("fayda_fan_id"),
                                     normalized.get("fayda_fin"))
            if held and await local_farmer(session, normalized["farmer_id"]) is not None:
                raise G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1], message=held)
        if not bearer_token:
            # Ingestion workers have no human bearer; the registry's own service client submits the normal
            # intake policy (service_bearer.py).
            from ..service_bearer import service_bearer

            bearer_token = await service_bearer()
        return await super().finalize_submission_with_session(submission_id, session, finalized_by,
            bearer_token=bearer_token, requester_sub=requester_sub, required_checked=True)


def _identity(row) -> dict:
    return {field: getattr(row, field, None) for field in IDENTITY_FIELDS}
