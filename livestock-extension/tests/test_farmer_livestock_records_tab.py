"""The farmer's page lists the farmer's Livestock records, read-only."""

import asyncio
import json
import os
from pathlib import Path

import pytest

from seed_rows import META, rows, translations, widgets

FARMER = "f9c6a359-9563-5a43-b0fe-6c7e452037a3"
LIVESTOCK = "997676d3-7008-59f9-b23e-613ad79bbb08"
TAB = "livestock_farmer_livestock_records_tab"
SECTION = "livestock_farmer_livestock_records_section_01"
MNEMONIC = "ls_farmer_livestock_records"
DOMAIN = Path(__file__).resolve().parents[2] / "translation" / "domain.json"
STATUS = {"ACTIVE": "Active", "INACTIVE": "Inactive", "ARCHIVED": "Archived"}


def only(table, key, value):
    [row] = [r for r in rows(table) if r[key] == value]
    return row


def table():
    schema = json.loads(only("g2p_register_sections", "section_id", SECTION)["section_ui_schema"])
    [found] = [w for w in widgets(schema) if w.get("widget") == "dialog-table"]
    return schema, found


def message_keys():
    columns = table()[1]["widget-data-columns"]
    keys = {TAB, MNEMONIC, "Livestock records"} | {c["widget-label"] for c in columns}
    for column in columns:
        keys |= {o["label"] for o in column.get("widget-data-source", {}).get("options", [])}
    return keys


def test_the_farmer_register_has_a_livestock_records_tab_after_the_farmer_tab():
    tab = only("g2p_register_ui_tabs", "tab_id", TAB)
    assert (tab["register_id"], tab["tab_label"]) == (FARMER, TAB)
    assert tab["is_active"] is True
    assert tab["tab_order"] > only("g2p_register_ui_tabs", "tab_id", "livestock_farmer_tab")["tab_order"]
    binding = only("g2p_register_ui_tab_sections", "tab_id", TAB)
    assert (binding["register_id"], binding["section_id"]) == (FARMER, SECTION)


def test_the_section_lists_the_livestock_records_linked_to_the_farmer():
    section = only("g2p_register_sections", "section_id", SECTION)
    assert (section["register_id"], section["section_register_id"], section["is_list"]) == (FARMER, LIVESTOCK, True)
    assert only("g2p_register_definitions", "register_id", LIVESTOCK)["master_register_id"] == FARMER
    assert table()[1]["widget-data-path"] == LIVESTOCK + ".records"


def test_the_section_is_read_only_and_in_no_intake_form():
    schema, found = table()
    assert schema["section-editable"] is False
    assert found["widget-readonly"] is True
    assert found["widget-data-operations"] == {"add": False, "edit": False, "remove": False}
    assert all(column["widget-readonly"] is True for column in found["widget-data-columns"])
    for intake in ("g2p_intake_form_ui_tab_sections", "g2p_intake_form_definitions"):
        assert SECTION not in json.dumps(rows(intake))


def test_the_columns_are_fields_of_the_record_and_codes_are_shown_as_words():
    columns = {c["column-key"]: c for c in table()[1]["widget-data-columns"]}
    assert list(columns) == ["functional_record_id", "registration_date", "registration_date_ec", "total_animals", "record_status"]
    twin = columns["registration_date_ec"]
    assert twin["widget"] == "parent-lookup"
    assert twin["widget-variant"] == "oan-ethiopian-twin"
    assert twin["widget-twin-save"] is False
    assert "widget-data-path" not in twin
    assert all(c.get("widget-data-path") == key for key, c in columns.items() if key != "registration_date_ec")
    options = columns["record_status"]["widget-data-source"]["options"]
    assert {o["value"]: o["label"] for o in options} == STATUS


def test_every_label_of_the_tab_has_an_english_entry():
    seeded, domain = translations(), json.loads(DOMAIN.read_text(encoding="utf-8"))
    for key in message_keys():
        assert seeded.get(key), key
        assert domain.get(key) == seeded[key], key


def test_every_label_of_the_tab_is_translated_in_every_language():
    url = os.environ.get("FARMER_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Requires disposable PostgreSQL from the metadata rehearsal")

    import asyncpg

    seed = (META / "registry-configurations/registry_languages.sql").read_text(encoding="utf-8")
    seed = seed.replace('"public"."registry_languages"', "pg_temp.registry_languages")

    async def seeded():
        connection = await asyncpg.connect(url.replace("postgresql+asyncpg://", "postgresql://"))
        try:
            await connection.execute("""
                CREATE TEMP TABLE registry_languages (
                    language_id text PRIMARY KEY, language_code text UNIQUE NOT NULL,
                    language_label text NOT NULL, language_flag_base64 text,
                    is_default boolean NOT NULL, core_translation json, domain_translation json
                )
            """)
            await connection.execute(seed)
            await connection.execute(seed)
            found = await connection.fetch("SELECT language_code, domain_translation FROM registry_languages")
        finally:
            await connection.close()
        return {row["language_code"]: json.loads(row["domain_translation"]) for row in found}

    labels = asyncio.run(seeded())
    assert set(labels) == {"en", "am", "om", "ti"}
    for key in message_keys():
        for code in ("am", "om", "ti"):
            assert labels[code].get(key) not in (None, "", labels["en"][key]), (code, key)


def test_the_record_number_is_a_link_to_the_record():
    found = table()[1]
    columns = {c["column-key"]: c for c in found["widget-data-columns"]}
    number = columns["functional_record_id"]
    # The one name a read-only table cell looks up in the widget registry.
    assert number["widget"] == "parent-lookup"
    # The record page's address is the register mnemonic in lower case.
    definition = only("g2p_register_definitions", "register_id", LIVESTOCK)
    assert number["oan-record-register"] == definition["register_mnemonic"].lower()
    assert number["oan-record-rows"] == found["widget-data-path"]
    assert [key for key, c in columns.items() if "oan-record-register" in c] == ["functional_record_id"]
