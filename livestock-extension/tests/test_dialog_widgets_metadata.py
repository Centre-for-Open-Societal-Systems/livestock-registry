"""The livestock dialogs use the OAN widgets registered in ui/staff-ui/overrides."""

import json
import pathlib
import re

import pytest
from seed_rows import rows, sections, widgets

ROOT = pathlib.Path(__file__).resolve().parents[2]
METADATA = ROOT / "livestock-extension" / "src" / "openg2p_registry_livestock_extension" / "meta_data" / "register-metadata"
REGISTER_TS = ROOT / "ui" / "staff-ui" / "overrides" / "src" / "oan" / "widgets" / "register.ts"

EVENT_TABLES = ("ls_health_event_details_table", "ls_vaccination_details_table",
                "ls_vital_event_details_table", "ls_breeding_details_table")


def tables():
    """{dialog-table widget-id: {column-key: column}} of the seeded sections."""
    return {w["widget-id"]: {c.get("column-key"): c for c in w.get("widget-data-columns", [])}
            for w in widgets(sections()) if w.get("widget") == "dialog-table"}


LIVESTOCK = "997676d3-7008-59f9-b23e-613ad79bbb08"
ANIMAL = "041a9f79-2142-548a-a15b-a4c76fc9f6f7"


NOT_DEAD = {"field": "health_status", "operator": "notIn", "value": ["DECEASED"]}
FEMALE = {"field": "gender", "operator": "in", "value": ["SEX_FEMALE", "FEMALE"]}
# Which animals each event dialog lists: never a dead one; only a female for
# breeding, and for a birth once Event Type is BIRTH.
PICKER_FILTERS = {
    "ls_health_event_details_table": [NOT_DEAD],
    "ls_vaccination_details_table": [NOT_DEAD],
    "ls_breeding_details_table": [NOT_DEAD, FEMALE],
    "ls_vital_event_details_table": [NOT_DEAD, {**FEMALE, "when": {"field": "event_type", "operator": "equals",
                                                                     "value": "BIRTH"}}],
}


def assert_picker(column, table):
    assert column["widget"] == "oan-animal-picker"
    assert column["widget-option-filter"] == PICKER_FILTERS[table]
    autofill = column["widget-autofill"]
    assert autofill["sourceSectionId"] == "livestock_animal_details_section_01"
    # A registered record's Edit dialogs read the animals of the record.
    assert (autofill["subjectRegisterId"], autofill["sourceRegisterId"]) == (LIVESTOCK, ANIMAL)
    assert autofill["fields"] == {"age": "age", "species": "species"}


def assert_vaccination_columns(columns):
    vaccine = columns["vaccine_type"]
    assert vaccine["widget"] == "select"
    assert vaccine["widget-filter-by"] == {"field": "species", "attribute": "species"}
    # The Master Data list stays on the column, so the server still checks the code.
    assert vaccine["widget-data-source"]["params"]["attribute_id"] == "VACCINE_TYPE"
    due = columns["next_due_date"]
    assert due["widget"] == "oan-next-due-date"
    assert due["widget-readonly"] is True
    assert due["widget-data-helptext"] == (
        "Calculated from the vaccination date and the vaccine. It cannot be changed here."
    )
    assert due["widget-date-offset"] == {"daysKey": "interval_days", "baseField": "vaccination_date",
                                         "optionsField": "vaccine_type", "listCode": "VACCINE_TYPE"}


def assert_animal_columns(columns):
    assert columns["age"]["widget"] == "oan-age"
    assert columns["age"]["widget-age-from-date"] == {"baseField": "date_of_birth"}
    rule = columns["ear_tag_id"]["widget-data-validation"]
    assert re.fullmatch(rule["pattern"], "ET0000000013")
    assert not re.fullmatch(rule["pattern"], "ET000013")


@pytest.mark.parametrize("table", EVENT_TABLES)
def test_event_dialog_ear_tag_is_the_animal_picker(table):
    assert_picker(tables()[table]["ear_tag_id"], table)


def test_vaccination_dialog_narrows_vaccines_and_fills_the_due_date():
    assert_vaccination_columns(tables()["ls_vaccination_details_table"])


def test_animal_dialog_has_live_age_and_the_ear_tag_format():
    assert_animal_columns(tables()["ls_animal_details_table"])


def test_every_oan_widget_in_the_metadata_is_registered():
    registered = set(re.findall(r"widget: '([a-z-]+)'", REGISTER_TS.read_text(encoding="utf-8")))
    used = set()
    for path in METADATA.glob("*.sql"):
        used |= set(re.findall(r'"widget": "(oan-[a-z-]+)"', path.read_text(encoding="utf-8")))
    assert used and used <= registered, used - registered


WIDGET_COMMON_KEYS = {
    "actions", "allSelected", "cancel", "change", "clear", "clearAll", "close", "dateMustBeInFuture",
    "dateMustBeInPast", "day", "deselectAll", "edit", "editDetails", "gregorianValue", "loading",
    "loadingOptions", "month", "moreSelected", "next", "nextLabel", "noOptionsFound", "noResults",
    "ofPages", "ok", "openCalendar", "page", "pageNumber", "previous", "previousLabel", "record",
    "records", "remove", "removeItem", "save", "search", "searchHint", "searchPlaceholder",
    "sectionModified", "sectionSaved", "select", "selectAll", "selectTitle", "selectedCount",
    "supportedDocuments", "upload", "view", "year",
}


def test_widget_common_text_is_available_in_every_seeded_language():
    english = next(row for row in rows("registry_languages") if row["language_code"] == "en")
    common = json.loads(english["core_translation"])["common"]
    assert WIDGET_COMMON_KEYS <= common.keys()

    # New locales inherit the English core translation. Existing locales receive its
    # missing common keys while keeping any translations they already have.
    source = (ROOT / "livestock-extension" / "src" / "openg2p_registry_livestock_extension" /
              "meta_data" / "registry-configurations" / "registry_languages.sql").read_text(encoding="utf-8")
    for language in ("am", "om", "ti"):
        assert f"'{language}'" in source
    assert "core_translation = COALESCE(existing.core_translation::jsonb, '{}'::jsonb)" in source
    assert "(EXCLUDED.core_translation::jsonb -> 'common') - ARRAY(" in source


def test_dialog_tables_do_not_use_radio_for_boolean_options():
    boolean_radios = [
        (table, key) for table, columns in tables().items() for key, column in columns.items()
        if column.get("widget") == "radio"
        and {option.get("value") for option in (column.get("widget-data-source") or {}).get("options", [])}
        == {True, False}
    ]
    assert not boolean_radios, boolean_radios
