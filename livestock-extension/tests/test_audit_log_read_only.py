"""The Audit section is read only: no Edit Details, no Add Record, and a change
request that adds, edits or removes an audit line is refused (G2R-808)."""
import asyncio
import importlib

import pytest

from seed_rows import sections

pytest.importorskip("openg2p_registry_core")

PACKAGE = "openg2p_registry_livestock_extension"
service_module = importlib.import_module(PACKAGE + ".register_domain.services.g2p_register_domain_service_audit_log")
errors = importlib.import_module("openg2p_registry_core.errors")

AUDIT_SECTION = "livestock_audit_log_details_section_01"


def _tables(node):
    if isinstance(node, dict):
        if node.get("widget") == "dialog-table":
            yield node
        for value in node.values():
            yield from _tables(value)
    elif isinstance(node, list):
        for value in node:
            yield from _tables(value)


def test_the_audit_section_has_no_edit_details_and_its_table_no_add_edit_or_remove():
    section = sections()[AUDIT_SECTION]
    # The portal hides Edit Details for a section that isn't editable and whose widgets are all read only.
    assert section["section-editable"] is False
    assert section["section-hide-edit-button"] is True
    tables = list(_tables(section))
    assert len(tables) == 1
    assert tables[0]["widget-readonly"] is True
    assert tables[0]["widget-data-operations"] == {"add": False, "edit": False, "remove": False}


def test_a_change_request_with_audit_lines_is_refused():
    service = object.__new__(service_module.G2PRegisterDomainServiceAuditLog)
    with pytest.raises(errors.G2PRegistryException) as refused:
        asyncio.run(service.validate_domain_attributes([{"edit_action": "ADD", "res_model": None}]))
    assert "recorded automatically" in str(refused.value.message)


def test_nothing_to_save_is_not_refused():
    service = object.__new__(service_module.G2PRegisterDomainServiceAuditLog)
    assert asyncio.run(service.validate_domain_attributes([])) is None
