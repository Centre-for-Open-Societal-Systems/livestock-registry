"""What an incoming message changes: a farmer's new name is taken over, the registration date is not filled in,
and a partner's values reach the checks as they were sent."""
import asyncio
import json
from pathlib import Path

import pytest
from jinja2 import Environment
from seed_rows import rows

PACKAGE = Path(__file__).resolve().parents[1] / "src/openg2p_registry_livestock_extension"
FARMER_REGISTER = "f9c6a359-9563-5a43-b0fe-6c7e452037a3"
IDENTITY = "livestock_farmer_identity_section_01"
# (list in the partner message, section it fills, field, Master Data list)
CHECKED = [
    ("animal_details", "ls_animal_details", "health_status", "LIVESTOCK_HEALTH_STATUS"),
    ("health_event_details", "ls_health_event_details", "event_type", "LIVESTOCK_HEALTH_EVENT_TYPE"),
    ("vital_event_details", "ls_vital_event_details", "event_type", "LIVESTOCK_VITAL_EVENT_TYPE"),
    ("breeding_details", "ls_breeding_details", "event_type", "LIVESTOCK_BREEDING_METHOD"),
    ("vital_event_details", "ls_vital_event_details", "cause", "LIVESTOCK_CAUSE_OF_DEATH"),
    ("breeding_details", "ls_breeding_details", "outcome", "LIVESTOCK_BREEDING_OUTCOME"),
]


def render(template, expanded):
    source = (PACKAGE / "templates" / template).read_text(encoding="utf-8")
    return json.loads(Environment().from_string(source).render(expanded=expanded))


def notice(**reference):
    return render("livestock_farmer_search_response_intake.j2",
                  {"farmer_reference": {"farmer_id": "FR-0123456789", **reference}})["ls_farmer_identity"][0]


def partner_message(details, **holding):
    holding["farmer_info"] = {"farmer_id": "FR-0123456789"}
    return render("dci_to_openg2p_livestock.json.j2", {"livestock_details": holding, **details})


def section_schema(mnemonic):
    found = [row for row in rows("g2p_register_sections") if row["section_mnemonic"] == mnemonic]
    assert len(found) == 1
    return json.loads(found[0]["section_ui_schema"])


def widgets(node):
    if isinstance(node, dict):
        if "widget-id" in node or "column-key" in node:
            yield node
        node = list(node.values())
    if isinstance(node, list):
        for item in node:
            yield from widgets(item)


def test_a_changed_name_is_sent_as_the_farmer_name_too():
    row = notice(first_name="Abebe", middle_name=" Kebede ", last_name="Tadesse")
    assert row["farmer_name"] == "Abebe Kebede Tadesse"
    assert notice(first_name="Abebe", middle_name="", last_name="Tadesse")["farmer_name"] == "Abebe Tadesse"
    assert "farmer_name" not in notice()


def test_the_change_request_may_carry_every_field_the_notice_sends():
    # The platform refuses a change request holding a field that no widget of the section shows.
    row = notice(fan="0000202611240001", fin="000012345678", first_name="Abebe", middle_name="Kebede",
                 last_name="Tadesse", gender="Female", birth_date="1985-03-15", mobile_number="912345678",
                 record_status="INACTIVE", record_status_reason="Moved away")
    shown = {w.get("widget-data-path") for w in widgets(section_schema("ls_farmer_identity"))}
    # functional_record_id is taken out of a change request (pipeline_change_request.py).
    assert {f"{FARMER_REGISTER}.{field}" for field in row if field != "functional_record_id"} <= shown


def test_the_record_title_follows_the_new_name():
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_livestock_extension.register_domain.services.g2p_register_domain_service_farmer import (
        G2PRegisterDomainServiceFarmer,
    )

    held = {"farmer_name": "Old Name", "farmer_id": "FR-0123456789"}
    changed = {**held, **notice(first_name="Abebe", last_name="Tadesse")}
    title = G2PRegisterDomainServiceFarmer.construct_record_name(None, changed)
    assert title == "Abebe Tadesse FR-0123456789"


def test_the_farmer_registration_date_is_neither_sent_nor_filled_in_on_screen():
    assert "registration_date" not in notice(first_name="Abebe", registration_date="2026-01-01")
    # A date widget with a "today" default fills an empty value, on the change request screen too.
    date = [w for w in widgets(section_schema("ls_farmer_identity")) if w.get("widget-id") == "registration_date"]
    assert len(date) == 1 and "widget-data-default" not in date[0]


@pytest.mark.parametrize("source,section,field,attribute", CHECKED)
def test_an_unknown_value_is_passed_on(source, section, field, attribute):
    assert partner_message({source: [{field: "something else"}]})[section][0][field].startswith("SOMETHING")
    assert partner_message({source: [{field: 7}]})[section][0][field] == "7"
    assert partner_message({source: [{}]})[section][0][field] in ("HEALTHY", "DISEASE", "BIRTH", "NATURAL", "UNKNOWN", "PENDING")


@pytest.mark.parametrize("source,section,field,known,default", [
    ("vital_event_details", "ls_vital_event_details", "cause", "Predation", "UNKNOWN"),
    ("breeding_details", "ls_breeding_details", "outcome", "Successful", "PENDING"),
])
def test_a_known_cause_or_outcome_is_kept_and_a_missing_one_gets_the_default(source, section, field, known, default):
    assert partner_message({source: [{field: known}]})[section][0][field] == known.upper()
    for event in ({}, {field: ""}, {field: None}):
        assert partner_message({source: [event]})[section][0][field] == default


@pytest.mark.parametrize("source,section,field,attribute", CHECKED)
def test_the_master_data_check_refuses_it_with_a_reason(source, section, field, attribute, monkeypatch):
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_core.errors import G2PRegistryException
    from openg2p_registry_core.services.g2p_attribute_value_validator import G2PAttributeValueValidator as Validator

    async def codes(self):
        return {attribute: {"HEALTHY", "DISEASE", "BIRTH", "NATURAL"}}

    monkeypatch.setattr(Validator, "enabled", property(lambda self: True))
    monkeypatch.setattr(Validator, "_load", codes)
    record = partner_message({source: [{field: "Unheard of"}]})[section][0]
    field_map = Validator.field_map_from_ui_schema(section_schema(section))
    with pytest.raises(G2PRegistryException) as refusal:
        asyncio.run(Validator.validate_records(Validator.__new__(Validator), [record], field_map=field_map))
    assert f"{field}='UNHEARD" in refusal.value.message and attribute in refusal.value.message


def test_quotes_line_breaks_and_backslashes_arrive_as_typed():
    text = 'Said "no"\nthen left \\ {{ 1 }}'
    result = partner_message({
        "animal_details": [{"name": text, "secondary_identifier": None}],
        "health_event_details": [{"treatment": text}],
    }, survey_info={"surveyor_name": text})
    assert result["ls_animal_details"][0]["animal_name"] == text
    assert result["ls_animal_details"][0]["secondary_identifier"] == ""
    assert result["ls_health_event_details"][0]["treatment"] == text
    assert result["ls_survey_personnel"][0]["surveyor_name"] == text


@pytest.mark.parametrize("value,expected", [
    (None, None), ("", None), ("   ", None), ("broken", None), ("nan", None),
    ("inf", None), (True, None), (False, None), (0, 0.0), ("0", 0.0),
    (" 9.01 ", 9.01), (9.01, 9.01), (-1.2, -1.2), ("1.2.3", None), ("²", None),
])
def test_partner_coordinates_are_json_numbers_or_null(value, expected):
    location = partner_message({}, place={"geo": {"latitude": value, "longitude": value}})["ls_livestock_location"][0]
    assert location["latitude"] == expected
    assert location["longitude"] == expected
    animal = partner_message({"animal_details": [{"weight": value}]})["ls_animal_details"][0]
    assert animal["weight"] == expected
