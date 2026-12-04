"""GENDER and LIVESTOCK_DISEASE follow the Gen1 codes of the ETH-OAN pack (openg2p-data PR #94):
what the registry writes is the new code, and 0015 moves what it already holds."""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1] / "src" / "openg2p_registry_livestock_extension"
REPO = pathlib.Path(__file__).resolve().parents[2]
MIGRATION = REPO / "docker" / "db-seed" / "migrations" / "0015_master_data_gen1_codes.sql"


def renamed():
    """(list_id, old, new) rows of the migration's code table."""
    return re.findall(r"\('(GENDER|LIVESTOCK_DISEASE)', '([^']+)', '([^']+)'\)", MIGRATION.read_text(encoding="utf-8"))


def test_the_migration_moves_farmer_gender_and_disease_in_every_table():
    text = MIGRATION.read_text(encoding="utf-8")
    for table, column in (("farmers", "gender"), ("livestocks", "farmer_gender"),
                          ("health_events", "disease_type"), ("vital_events", "disease_type")):
        for prefix in ("g2p_register_", "g2p_register_history_", "g2p_intake_form_"):
            assert f"UPDATE {prefix}{table} t SET {column} = c.new_code" in text, (prefix + table)
    assert ("GENDER", "MALE", "Male") in renamed() and ("GENDER", "FEMALE", "Female") in renamed()
    # Animal sex is LIVESTOCK_SEX, not GENDER: the Animal register is not converted.
    assert "g2p_register_animals" not in text and "041a9f79-2142-548a-a15b-a4c76fc9f6f7" not in text


def test_odk_writes_no_disease_code_the_migration_replaces():
    template = (ROOT / "templates" / "odk_to_livestock_intake.j2").read_text(encoding="utf-8")
    written = set(re.findall(r"'\w+': '(LIVESTOCK_DISEASE_\w+|[a-z_]+)'", template.split("{% set disease_map")[1].split("} %}")[0]))
    old = {o for list_id, o, _ in renamed() if list_id == "LIVESTOCK_DISEASE"}
    assert written and not written & old
    assert {n for list_id, _, n in renamed() if list_id == "LIVESTOCK_DISEASE"} <= written


def test_the_record_farmer_profile_offers_the_gender_codes():
    text = (ROOT / "meta_data" / "zz-oan" / "96_record_farmer_profile.sql").read_text(encoding="utf-8")
    assert '{"label": "Male", "value": "Male"}, {"label": "Female", "value": "Female"}' in text
    assert '"value": "MALE"' not in text and '"value": "FEMALE"' not in text
