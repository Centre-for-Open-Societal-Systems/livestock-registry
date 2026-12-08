"""Check the farmer named on a Livestock intake, and link the intake to it.

The livestock registry only (a) checks that the farmer exists and is approved in the
Farmer Registry and (b) links the intake to that farmer by Farmer ID (the Fayda ID is
optional). Validate runs the check read-only; Submit runs it again and stores the
normalized IDs. Nothing else of the farmer's record is read or kept here.
"""
import asyncio
from importlib import import_module
import logging

from sqlalchemy import select
from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException
from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService

from ..direct_approval import DirectApprovalClosed
from ..fayda_id_view import FaydaIdMixin
from ..intake_upsert_hook import IntakeUpsertHook
from ..required_intake import RequiredFieldsMixin
from .configuration import configured_lookup
from .messages import FARMER_REFERENCE_LINKED, UNAVAILABLE, explain
from .profile import FarmerReferenceError, IDENTITY_FIELDS, intake_identity

_logger = logging.getLogger("oan-farmer-reference-validate")
LINKED_REGISTERS = {"Livestock"}
_DEADLINE_SECONDS = 8.0


def domain_models():
    """The extension's register models, resolved as the platform resolves the domain extension."""
    return import_module("openg2p_registry_extensions.register_domain.models")


def issue_code(code: str) -> str:
    """The Validate issue code for a refusal."""
    if code in UNAVAILABLE or code == "FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED":
        return "LOOKUP_UNAVAILABLE"
    return "FARMER_IDENTITY_MISMATCH" if code == "FARMER_REFERENCE_IDENTITY_MISMATCH" else "FARMER_NOT_FOUND"


async def verify_farmer(declared: dict, lookup=None) -> None:
    """Raise FarmerReferenceError unless the declared IDs name one approved Farmer Registry farmer."""
    client = lookup or configured_lookup()
    try:
        # The HTTP timeout applies to each phase (connect, then the answer); the whole lookup gets two.
        async with asyncio.timeout(2 * (getattr(getattr(client, "config", None), "timeout_seconds", None) or _DEADLINE_SECONDS)):
            await client.lookup(declared.get("farmer_id"), declared.get("fayda_fan_id"), fin=declared.get("fayda_fin"))
    except (TimeoutError, OSError) as error:
        raise FarmerReferenceError("FARMER_REFERENCE_LOOKUP_UNAVAILABLE") from error


async def farmer_problem(identity: dict, lookup=None):
    """(issue code, sentence) when the farmer cannot be used, else None. Never raises."""
    ids = {key: identity[key] for key in IDENTITY_FIELDS if identity.get(key)}
    try:
        declared = intake_identity(ids)
        if not declared.get("farmer_id"):
            raise FarmerReferenceError("FARMER_REFERENCE_FARMER_ID_REQUIRED")
        await verify_farmer(declared, lookup)
    except FarmerReferenceError as error:
        return issue_code(str(error)), explain(str(error), ids)
    except Exception as error:  # noqa: BLE001 - signing or transport failure: the person is told to retry
        _logger.warning("Farmer lookup failed: %s", type(error).__name__)
        return "LOOKUP_UNAVAILABLE", explain("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", ids)
    return None


class FarmerLinkIntakeService(FaydaIdMixin, RequiredFieldsMixin, IntakeUpsertHook, DirectApprovalClosed,
                              G2PIntakeFormDataService):
    # The mixins are the intake rules every channel shares (fayda_id_view.py,
    # required_intake.py, intake_upsert_hook.py, direct_approval.py).

    async def _linked_row(self, submission_id, session):
        """The Livestock intake row of the submission, or None for any other register."""
        submission = await self._get_submission_or_error(submission_id, session)
        definition = await self._get_register_definition(submission.register_id, session)
        if definition.register_mnemonic not in LINKED_REGISTERS:
            return None
        root = getattr(domain_models(), "G2PIntakeForm" + definition.register_mnemonic)
        rows = (await session.execute(select(root).where(root.submission_id == submission_id))).scalars().all()
        return rows[0] if len(rows) == 1 else None

    async def validate_submission_for_approval_with_session(self, submission_id, session):
        """Validate also looks the farmer up (read only), so a wrong or unknown Farmer ID is
        reported here and not first by Submit."""
        result = await super().validate_submission_for_approval_with_session(submission_id, session)
        row = None if result.issues else await self._linked_row(submission_id, session)
        problem = await farmer_problem(_identity(row)) if row is not None and row.farmer_id else None
        if problem:
            from openg2p_registry_core.schemas.intake_form import IntakeSubmissionValidationIssue
            from ..required_fields import join_sentences

            result.issues.append(IntakeSubmissionValidationIssue(code=problem[0], message=join_sentences([problem[1]])))
            result.is_valid = False
        return result

    async def finalize_submission_with_session(self, submission_id, session, finalized_by=None,
                                                bearer_token=None, requester_sub=None):
        # An incomplete intake is refused before the Farmer Registry is asked.
        await self.ensure_complete_on_finalize(submission_id, session)
        row = await self._linked_row(submission_id, session)
        if row is not None:
            problem = await farmer_problem(_identity(row))
            if problem:
                raise G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1], message=problem[1])
            # The link: the normalized IDs the Farmer Registry confirmed.
            for field, value in intake_identity(_identity(row)).items():
                setattr(row, field, value)
            row.farmer_reference_status = FARMER_REFERENCE_LINKED
            await session.flush()
        return await super().finalize_submission_with_session(submission_id, session, finalized_by,
            bearer_token=bearer_token, requester_sub=requester_sub, required_checked=True)


def _identity(row) -> dict:
    return {field: getattr(row, field, None) for field in IDENTITY_FIELDS}
