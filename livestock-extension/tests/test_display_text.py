"""Display text: sentence case labels, DD/MM/YYYY messages, key-based intake tab."""

import re

from seed_rows import META, rows, translations

KEY = re.compile(r"^[a-z][a-z0-9_]*$")  # G2PRegisterUITab.validate_tab_label


def seeded():
    return "".join(p.read_text(encoding="utf-8") for p in (META / "register-metadata").glob("*.sql"))


def test_date_messages_use_the_form_date_format():
    messages = {k: v for k, v in translations().items() if k.startswith("validation_") and "_min" in k}
    assert len(messages) >= 13
    for key, text in messages.items():
        assert "1900-01-01" not in text and text.endswith("on or after 01/01/1900."), key
    assert translations()["validation_retag_date_min"].startswith("Date of retagging:")


def test_fayda_and_veterinarian_messages_name_the_labelled_field():
    shown = translations()
    assert shown["validation_fayda_fan_id"].startswith("Fayda FAN:")
    assert "Fayda Alias Number (FAN)" not in shown["validation_fayda_fan_id"]
    assert shown["validation_veterinarian_name"].startswith("Veterinarian:")


def test_animal_table_labels_are_sentence_case():
    text = seeded()
    for old, new in [("Livestock Ear Tag", "Ear tag"), ("Quantity (Head Count)", "Number of animals (head count)"),
                     ("Secondary Identifier", "Secondary identifier"), ("Add Livestock Details", "Add livestock details"),
                     ("Related model", "Record type")]:
        assert new in text, old


def test_register_descriptions_and_subject_are_sentence_case():
    definitions = rows("g2p_register_definitions")
    assert len(definitions) == 10
    for row in definitions:
        text = row["register_description"]
        assert text == text[0] + text[1:].lower() or text.startswith("Animals in"), text
    assert "Livestock records" in {r["register_subject"] for r in definitions}


def test_intake_tab_is_a_translated_key():
    keys = [r["tab_label"] for r in rows("g2p_intake_form_ui_tabs")
            if translations().get(r["tab_label"]) == "Livestock intake"]
    assert keys and all(KEY.match(key) for key in keys)
    assert translations()["livestock_livestock_tab"] == "Farmer and holding"


def test_record_tabs_have_different_names():
    """G2R-841: the farmer/holding tab and the animals tab were both "Livestock"."""
    shown = translations()
    assert shown["livestock_livestock_tab"] != shown["livestock_animal_tab"]


def test_list_headers_and_status_codes_are_translated():
    shown = translations()
    for key, text in {"ear_tag_id": "Ear tag", "farmer_name": "Farmer name", "total_animals": "Total livestock",
                      "fayda_fan_id": "Fayda FAN ID", "FINAL": "Submitted", "ADD": "New"}.items():
        assert shown[key] == text
