"""Register the registry-scoped approval task service in place of the platform's."""
import logging
from pathlib import Path

from openg2p_fastapi_common.context import component_registry, get_async_session_maker
from openg2p_registry_core.controller_services import G2PAweProxyControllerService
from openg2p_registry_core.helpers import AWEClientError, AweHelper
from sqlalchemy import text

from .awe_task_scope import ScopedAweTasksMixin

_logger = logging.getLogger("oan-awe-task-scope")

CHANGE_REQUEST_ARTIFACT = "registry.change_request"


class ScopedAweProxyControllerService(ScopedAweTasksMixin, G2PAweProxyControllerService):
    scope_package_dir = Path(__file__).resolve().parent

    async def _refuse_intake_without_farmer(self, submission_id):
        """An intake waits for its Farmer: refused before the engine records an approval the registry cannot apply."""
        from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException
        from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService

        async with get_async_session_maker()() as session:
            held = await G2PIntakeFormDataService.get_component().approval_hold(submission_id, session)
        if held:
            raise G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1], message=held)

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
