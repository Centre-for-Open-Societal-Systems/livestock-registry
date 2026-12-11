import logging

from openg2p_registry_core.services import G2PRegisterDomainService

from .plain_text import name_part
from .domain_validation_utils import validation_error

_logger = logging.getLogger("g2p-register-domain-service")


class G2PRegisterDomainServiceAuditLog(G2PRegisterDomainService):

    async def validate_domain_attributes(self, records: list[dict]):
        """Audit lines are written by the system on every approved change
        (audit_snapshot.write_audit_snapshot, which adds them directly, not through
        a change request) and are never edited: a change request or save that adds,
        edits or removes one is refused (G2R-808). The section is read only in the
        portal too; this also covers the API."""
        if records:
            validation_error(
                "Audit log entries are recorded automatically and can't be added, edited or removed."
            )

    def construct_search_text(self, payload: dict, extra: list[str] = None) -> str:
        _logger.info("Constructing search text for audit log record")

        keys = [
            "functional_record_id",
            "res_model",
            "animal_id",
            "action_type",
            "user_name",
            "user_role",
            "ip_address",
            "session_id",
        ]
        search_text = []
        if extra:
            search_text.extend(str(item).strip() for item in extra if str(item).strip())
        search_text.extend(
            str(payload.get(key) or "").strip()
            for key in keys
            if str(payload.get(key) or "").strip()
        )

        return " ".join(search_text).strip()

    def construct_record_name(self, payload: dict, extra: list[str] = None) -> str:
        _logger.info("Constructing record name for audit log record")

        keys = ["action_type", "res_model"]
        record_name = []
        if extra:
            record_name.extend(str(item).strip() for item in extra if str(item).strip())
        record_name.extend(
            name_part(key, payload.get(key))
            for key in keys
            if str(payload.get(key) or "").strip()
        )

        return " ".join(record_name).strip()
