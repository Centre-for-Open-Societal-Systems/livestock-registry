import logging

from openg2p_registry_core.services import G2PRegisterDomainService

from .plain_text import name_part
from .audit_snapshot import AuditSnapshotMixin

_logger = logging.getLogger("g2p-register-domain-service")

class G2PRegisterDomainServiceVaccineSchedule(AuditSnapshotMixin, G2PRegisterDomainService):

    async def validate_domain_attributes(self, records: list[dict]):
        from .field_rules import validate_record_fields
        await validate_record_fields(records, table=True)

    def construct_search_text(self, payload: dict, extra: list[str] = None) -> str:
        _logger.info("Constructing search text for vaccine schedule record")

        keys = [
            "functional_record_id",
            "vaccine_name",
            "species",
            "notes",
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
        _logger.info("Constructing record name for vaccine schedule record")

        keys = ["vaccine_name", "species"]
        record_name = []
        if extra:
            record_name.extend(str(item).strip() for item in extra if str(item).strip())
        record_name.extend(
            name_part(key, payload.get(key))
            for key in keys
            if str(payload.get(key) or "").strip()
        )

        return " ".join(record_name).strip()
