"""The Animals page (ui/staff-ui overrides) stays in step with the metadata: the
fields a bulk update sends are the Livestock Details section's columns, and the
register, tab and section it names exist."""

import pathlib
import re

from seed_rows import rows, sections, widgets

ROOT = pathlib.Path(__file__).resolve().parents[2]
OVERRIDES = ROOT / "ui" / "staff-ui" / "overrides" / "src"
ANIMALS_TS = OVERRIDES / "oan" / "animals" / "animals.ts"


def constant(name):
    return re.search(rf"export const {name} = '([^']+)'", ANIMALS_TS.read_text(encoding="utf-8")).group(1)


def animal_section_columns():
    for widget in widgets(sections()["livestock_animal_details_section_01"]):
        if widget.get("widget-id") == "ls_animal_details_table":
            return [c["column-key"] for c in widget["widget-data-columns"]
                    if c.get("widget") != "oan-ethiopian-twin"]
    raise AssertionError("Livestock Details table not found")


def test_bulk_update_sends_exactly_the_section_columns():
    text = ANIMALS_TS.read_text(encoding="utf-8")
    fields = re.findall(r"'([a-z_]+)'", text[text.index("const SECTION_FIELDS"):text.index("];", text.index("const SECTION_FIELDS"))])
    assert set(fields) - {"internal_record_id", "link_internal_record_id"} == set(animal_section_columns()) - {"species_rules"}  # filled from the species list, not stored


def test_register_tab_and_section_ids_match_the_metadata():
    definitions = {r["register_id"]: r["register_mnemonic"] for r in rows("g2p_register_definitions")}
    assert definitions[constant("LIVESTOCK_REGISTER")] == "Livestock"
    assert definitions[constant("ANIMAL_REGISTER")] == "Animal"
    assert (constant("ANIMAL_TAB"), constant("ANIMAL_SECTION")) in {
        (r["tab_id"], r["section_id"]) for r in rows("g2p_register_ui_tab_sections")}


def test_page_is_guarded_and_linked_from_the_header():
    layout = (OVERRIDES / "app" / "[locale]" / "animals" / "layout.tsx").read_text(encoding="utf-8")
    assert "RequireAction action={REGISTER_ACTIONS.view}" in layout
    header = (OVERRIDES / "components" / "layout" / "Header.tsx").read_text(encoding="utf-8")
    assert "<Can action={REGISTER_ACTIONS.view}>" in header and "/animals" in header
