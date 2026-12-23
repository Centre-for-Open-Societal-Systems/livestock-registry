"""The livestock event and status dropdowns read their values from Master Data lists."""

import pytest
from seed_rows import sections

EXPECTED = {
    "animal_details": {"health_status": "LIVESTOCK_HEALTH_STATUS", "vaccination_status": "LIVESTOCK_VACCINATION_STATUS"},
    "health_event_details": {"event_type": "LIVESTOCK_HEALTH_EVENT_TYPE", "location": "LIVESTOCK_EVENT_LOCATION"},
    "vital_event_details": {"event_type": "LIVESTOCK_VITAL_EVENT_TYPE", "cause": "LIVESTOCK_CAUSE_OF_DEATH",
                            "location": "LIVESTOCK_EVENT_LOCATION"},
    "breeding_details": {"event_type": "LIVESTOCK_BREEDING_METHOD", "outcome": "LIVESTOCK_BREEDING_OUTCOME",
                         "location": "LIVESTOCK_EVENT_LOCATION"},
    "retagging_details": {"reason": "LIVESTOCK_RETAG_REASON"},
}
def sources(schema):
    found = {}

    def walk(node):
        if isinstance(node, dict):
            key = node.get("column-key") or node.get("widget-id")
            if key and isinstance(node.get("widget-data-source"), dict):
                found.setdefault(key, []).append(node["widget-data-source"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(schema)
    return found


def assert_from_master_data(found, expected):
    for field, attribute_id in expected.items():
        assert found.get(field), f"{field} has no dropdown"
        for source in found[field]:
            assert source.get("type") == "api", f"{field} is still {source.get('type')}"
            assert source.get("params", {}).get("attribute_id") == attribute_id
            # value_id carries the list prefix; the stored value is the code.
            assert source.get("valueKey") == "value_code"


@pytest.mark.parametrize("section", sorted(EXPECTED))
def test_the_section_reads_its_dropdowns_from_master_data(section):
    matching = [schema for section_id, schema in sections().items()
                if section_id.startswith(f"livestock_{section}_section_")]
    assert matching, f"{section} not found"
    for schema in matching:
        assert_from_master_data(sources(schema), EXPECTED[section])
