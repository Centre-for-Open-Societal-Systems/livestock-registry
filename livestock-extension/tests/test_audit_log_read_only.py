"""The Audit section is read only: no Edit Details, no Add Record, and a change
request that adds, edits or removes an audit line is refused (G2R-808)."""
import asyncio
import importlib
import json
import re
from pathlib import Path

import pytest

pytest.importorskip("openg2p_registry_core")

PACKAGE = "openg2p_registry_livestock_extension"
service_module = importlib.import_module(PACKAGE + ".register_domain.services.g2p_register_domain_service_audit_log")
errors = importlib.import_module("openg2p_registry_core.errors")

META = Path(__file__).resolve().parents[2] / "livestock-extension" / "src" / PACKAGE / "meta_data" / "register-metadata"
AUDIT_SECTION = "livestock_audit_log_details_section_01"


def _section(name: str) -> dict:
    line = next(line for line in (META / name).read_text(encoding="utf-8").splitlines()
                if '{"panels"' in line and (f"'{AUDIT_SECTION}'" in line or line.startswith("SET section_ui_schema")))
    return json.loads(re.search(r"'(\{\"panels\".*\})'", line).group(1))


def _tables(node):
    if isinstance(node, dict):
        if node.get("widget") == "dialog-table":
            yield node
        for value in node.values():
            yield from _tables(value)
    elif isinstance(node, list):
        for value in node:
            yield from _tables(value)


@pytest.mark.parametrize("name", ["g2p_register_sections.sql", "patch_ls_audit_log_details_sync_ui_schema.sql"])
def test_the_audit_section_has_no_edit_details_and_its_table_no_add_edit_or_remove(name):
    section = _section(name)
    # The portal hides Edit Details for a section that isn't editable and whose widgets are all read only.
    assert section["section-editable"] is False
    assert section["section-hide-edit-button"] is True
    tables = list(_tables(section))
    assert len(tables) == 1
    assert tables[0]["widget-readonly"] is True
    assert tables[0]["widget-data-operations"] == {"add": False, "edit": False, "remove": False}


def test_the_patch_keeps_the_seed_read_only():
    assert _section("g2p_register_sections.sql") == _section("patch_ls_audit_log_details_sync_ui_schema.sql")


def test_a_change_request_with_audit_lines_is_refused():
    service = object.__new__(service_module.G2PRegisterDomainServiceAuditLog)
    with pytest.raises(errors.G2PRegistryException) as refused:
        asyncio.run(service.validate_domain_attributes([{"edit_action": "ADD", "res_model": None}]))
    assert "recorded automatically" in str(refused.value.message)


def test_nothing_to_save_is_not_refused():
    service = object.__new__(service_module.G2PRegisterDomainServiceAuditLog)
    assert asyncio.run(service.validate_domain_attributes([])) is None
