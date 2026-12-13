"""Disease type of a health or vital event is a list of LIVESTOCK_DISEASE codes (several diseases per event)."""
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "src" / "openg2p_registry_livestock_extension"
REPO = Path(__file__).resolve().parents[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


codes = load("disease_codes_under_test", ROOT / "register_domain" / "services" / "disease_codes.py")


def test_a_text_is_read_as_a_list_of_codes():
    assert codes.disease_codes("fmd") == ["fmd"]
    assert codes.disease_codes("fmd, ppr;fmd anthrax") == ["fmd", "ppr", "anthrax"]
    assert codes.disease_codes(["ppr", None, " fmd ", "ppr"]) == ["ppr", "fmd"]
    assert codes.disease_codes(None) == [] and codes.disease_codes("  ") == []
    assert codes.coerce_disease_codes("fmd,ppr") == ["fmd", "ppr"]
    assert codes.coerce_disease_codes("") is None and codes.coerce_disease_codes(["fmd"]) == ["fmd"]


def test_the_stored_list_is_sorted_and_blank_is_none():
    record = {"disease_type": "ppr Fmd FMD"}
    codes.normalize_disease_type(record)
    assert record["disease_type"] == ["Fmd", "ppr"]
    blank = {"disease_type": []}
    codes.normalize_disease_type(blank)
    assert blank["disease_type"] is None
    assert codes.same_diseases_text(["PPR", "fmd"]) == json.dumps(["fmd", "ppr"])


def test_search_text_joins_the_codes():
    assert codes.search_word(["fmd", "ppr"]) == "fmd ppr" and codes.search_word(None) == ""


def test_the_form_asks_for_several_diseases_in_every_copy_of_the_dialogs():
    meta = ROOT / "meta_data" / "register-metadata"
    for name in ("g2p_register_sections.sql", "patch_ls_health_event_details_sync_ui_schema.sql",
                 "patch_ls_vital_event_details_sync_ui_schema.sql"):
        text = (meta / name).read_text(encoding="utf-8")
        widgets = re.findall(r'\{"widget": "([a-z-]+)", "column-key": "disease_type"', text)
        assert widgets and set(widgets) == {"multi-select"}, name


def test_the_models_hold_a_jsonb_list_and_the_migration_converts_old_text_columns():
    for model in ("health_event", "vital_event"):
        source = (ROOT / "register_domain" / "models" / f"{model}.py").read_text(encoding="utf-8")
        assert "disease_type: Mapped[list[str]] = mapped_column(JSONB" in source
    sql = (REPO / "docker" / "db-seed" / "migrations" / "0018_disease_type_list.sql").read_text(encoding="utf-8")
    assert "ALTER COLUMN disease_type TYPE jsonb" in sql
    for register in ("health_events", "vital_events"):
        for prefix in ("g2p_register_", "g2p_register_history_", "g2p_intake_form_"):
            assert prefix + register in sql
