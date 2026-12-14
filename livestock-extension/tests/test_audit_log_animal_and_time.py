"""Audit log entries name the animal they are about and show the time of the
change, not only the day (E2E TC100)."""
import importlib
import json
import re
from pathlib import Path

import pytest
from seed_rows import rows, sections, widgets

pytest.importorskip("openg2p_registry_core")

PACKAGE = "openg2p_registry_livestock_extension"
snapshot = importlib.import_module(PACKAGE + ".register_domain.services.audit_snapshot")
audit_service = importlib.import_module(PACKAGE + ".register_domain.services.g2p_register_domain_service_audit_log")
schemas = importlib.import_module(PACKAGE + ".register_domain.schemas.audit_log")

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


def _section_columns() -> dict:
    return {column["column-key"]: column for widget in widgets(sections()[AUDIT_SECTION])
            for column in widget.get("widget-data-columns", [])}


def test_the_audit_table_shows_the_animal_and_the_time():
    columns = _section_columns()
    assert columns["animal_id"]["widget-readonly"] is True
    timestamp = columns["event_timestamp"]
    assert timestamp["widget"] == "datetime"
    assert timestamp["widget-data-format"]["dateTimeFormat"] == "DD/MM/YYYY HH:mm:ss"


def test_the_audit_search_results_show_the_animal():
    (schema,) = [r for r in rows("g2p_register_schemas") if r["register_id"] == AUDIT_REGISTER]
    assert {"field_name": "animal_id", "display_label": "Animal ID", "order": 5} in json.loads(
        schema["search_result_schema"])


def test_existing_databases_get_the_animal_id_column():
    model = (Path(snapshot.__file__).resolve().parents[1] / "models" / "audit_log.py").read_text(encoding="utf-8")
    assert "animal_id" in model
    root = Path(__file__).resolve().parents[2]
    migration = (root / "docker" / "db-seed" / "migrations" / "0016_audit_log_animal_id.sql").read_text(encoding="utf-8")
    for table in ("g2p_register_audit_logs", "g2p_register_history_audit_logs", "g2p_intake_form_audit_logs"):
        assert f"ALTER TABLE {table}\n    ADD COLUMN IF NOT EXISTS animal_id VARCHAR;" in migration
