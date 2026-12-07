"""Audit log entries name the animal they are about and show the time of the
change, not only the day (E2E TC100)."""
import importlib
import json
import re
from pathlib import Path

import pytest

pytest.importorskip("openg2p_registry_core")

PACKAGE = "openg2p_registry_livestock_extension"
snapshot = importlib.import_module(PACKAGE + ".register_domain.services.audit_snapshot")
audit_service = importlib.import_module(PACKAGE + ".register_domain.services.g2p_register_domain_service_audit_log")
schemas = importlib.import_module(PACKAGE + ".register_domain.schemas.audit_log")

META = Path(__file__).resolve().parents[2] / "livestock-extension" / "src" / PACKAGE / "meta_data" / "register-metadata"
AUDIT_SECTION = "livestock_audit_log_details_section_01"
AUDIT_REGISTER = "6a3699f0-4b17-5d0d-b8b3-4822bfdab7aa"


def test_the_affected_animal_comes_from_the_row_or_the_stored_record():
    animal_id = snapshot.affected_animal_id
    assert animal_id({"ear_tag_id": "ET0000000001", "vaccine_type": "X"}, None) == "ET0000000001"
    assert animal_id({"secondary_identifier": "FLOCK-7"}, None) == "FLOCK-7"
    # A DELETE row carries no values: the stored record names the animal.
    assert animal_id({"edit_action": "DELETE"}, {"ear_tag_id": "ET0000000002"}) == "ET0000000002"
    assert animal_id({"ear_tag_id": " "}, {"secondary_identifier": "HIVE-1"}) == "HIVE-1"
    # The Livestock holding itself is not about one animal.
    assert animal_id({"woreda": "ET010101"}, {"farmer_id": "FR-0000000001"}) is None


def test_the_animal_is_stored_searchable_and_in_the_schema():
    assert "animal_id" in schemas.G2PSchemaAuditLog.__annotations__
    service = object.__new__(audit_service.G2PRegisterDomainServiceAuditLog)
    text = service.construct_search_text({"res_model": "Vaccination", "animal_id": "ET0000000001"})
    assert "ET0000000001" in text.split()


def _section_columns(sql: str) -> dict:
    # The seed's INSERT line for the audit section, or the patch's SET line.
    line = next(line for line in sql.splitlines()
                if '{"panels"' in line and (f"'{AUDIT_SECTION}'" in line or line.startswith("SET section_ui_schema")))
    schema = json.loads(re.search(r"'(\{\"panels\".*\})'", line).group(1))
    columns = {}

    def walk(node):
        if isinstance(node, dict):
            for column in node.get("widget-data-columns", []):
                columns[column["column-key"]] = column
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(schema)
    return columns


@pytest.mark.parametrize("name", ["g2p_register_sections.sql", "patch_ls_audit_log_details_sync_ui_schema.sql"])
def test_the_audit_table_shows_the_animal_and_the_time(name):
    columns = _section_columns((META / name).read_text(encoding="utf-8"))
    assert columns["animal_id"]["widget-readonly"] is True
    timestamp = columns["event_timestamp"]
    assert timestamp["widget"] == "datetime"
    assert timestamp["widget-data-format"]["dateTimeFormat"] == "DD/MM/YYYY HH:mm:ss"


def test_the_patch_matches_the_seed():
    seed = (META / "g2p_register_sections.sql").read_text(encoding="utf-8")
    patch = (META / "patch_ls_audit_log_details_sync_ui_schema.sql").read_text(encoding="utf-8")
    assert _section_columns(seed) == _section_columns(patch)
    seed_line = next(line for line in (META / "g2p_register_schemas.sql").read_text(encoding="utf-8").splitlines()
                     if line.startswith(f"('{AUDIT_REGISTER}'"))
    search = re.match(rf"\('{AUDIT_REGISTER}','\[\]','(\[.*?\])',", seed_line).group(1)
    assert f"search_result_schema = '{search}'::json" in patch
    assert {"field_name": "animal_id", "display_label": "Animal ID", "order": 5} in json.loads(search)


def test_existing_databases_get_the_animal_id_column():
    model = (Path(snapshot.__file__).resolve().parents[1] / "models" / "audit_log.py").read_text(encoding="utf-8")
    assert "animal_id" in model
    root = Path(__file__).resolve().parents[2]
    migration = (root / "docker" / "db-seed" / "migrations" / "0016_audit_log_animal_id.sql").read_text(encoding="utf-8")
    for table in ("g2p_register_audit_logs", "g2p_register_history_audit_logs", "g2p_intake_form_audit_logs"):
        assert f"ALTER TABLE {table}\n    ADD COLUMN IF NOT EXISTS animal_id VARCHAR;" in migration
