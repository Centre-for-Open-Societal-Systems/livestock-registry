"""Display text for status codes, task context values and tab label keys."""

from seed_rows import rows, translations


def test_status_codes_have_display_text():
    texts = translations()
    for key, text in {"ADD": "New", "APPROVED": "Approved", "REJECTED": "Rejected", "in_review": "In review",
                      "request_created": "Request created", "completed": "Completed", "skipped": "Skipped"}.items():
        assert texts[key] == text, key


def test_task_context_values_have_display_text():
    texts = translations()
    assert texts["registry.change_request.livestock.default"] == "Livestock change"
    assert texts["registry.change_request.livestock-farmer.default"] == "Farmer reference change"
    assert texts["registry.change_request.livestock-farmer.verified-update-skips-review"] == "Farmer reference change (verified)"
    assert texts["registry.intake_form.livestock.default"] == "Livestock intake"
    assert texts["registry.change_request"] == "Change request" and texts["registry.intake_form"] == "Intake form"
    assert texts["ls_farmer_identity"] == "Farmer identity" and texts["UPDATE"] == "Update"


def test_every_register_mnemonic_has_display_text():
    mnemonics = {r["register_mnemonic"] for r in rows("g2p_register_definitions")}
    texts = translations()
    for mnemonic in ("Animal", "Livestock", "Farmer", "VitalEvent", "Breeding", "Vaccination", "Retagging",
                     "VaccineSchedule", "AuditLog", "HealthEvent"):
        assert mnemonic in mnemonics and mnemonic in texts, mnemonic


def test_every_tab_label_key_in_the_seeds_has_an_english_entry():
    tabs = {r["tab_label"] for table in ("g2p_register_ui_tabs", "g2p_intake_form_ui_tabs") for r in rows(table)}
    assert {"livestock_farmer_tab", "livestock_livestock_tab", "livestock_animal_tab", "livestock_health_event_tab",
            "livestock_vital_event_tab", "livestock_import_batch_tab"} <= tabs
    texts = translations()
    missing = [key for key in tabs if not texts.get(key)]
    assert not missing, missing
