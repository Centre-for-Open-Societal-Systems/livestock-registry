"""Idempotent component registration using the upstream Farmer pattern."""
from openg2p_fastapi_common.context import component_registry
from openg2p_registry_core.services.g2p_register_change_request_service import G2PRegisterChangeRequestService
from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService

from ..direct_approval import DirectApprovalClosed
from .validate import FarmerLinkIntakeService


class GuardedChangeRequestService(DirectApprovalClosed, G2PRegisterChangeRequestService):
    """Unchanged platform service; a change request is approved only through its workflow."""


def install():
    for extension, base in ((FarmerLinkIntakeService, G2PIntakeFormDataService),
                            (GuardedChangeRequestService, G2PRegisterChangeRequestService)):
        instance = next((item for item in component_registry if isinstance(item, extension)), None) or extension()
        if instance in component_registry:
            component_registry.remove(instance)
        first = next((index for index, item in enumerate(component_registry) if isinstance(item, base)), len(component_registry))
        component_registry.insert(first, instance)
