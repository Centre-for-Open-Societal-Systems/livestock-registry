"""The farmer's details Livestock keeps and LIVESTOCK_DISEASE follow the Gen1 codes of the ETH-OAN pack
(openg2p-data PR #94): what the registry writes is the new code, and 0015 moves what it already holds."""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1] / "src" / "openg2p_registry_livestock_extension"
REPO = pathlib.Path(__file__).resolve().parents[2]
MIGRATION = REPO / "docker" / "db-seed" / "migrations" / "0015_master_data_gen1_codes.sql"
FARMER_LISTS = ("GENDER", "MARITAL_STATUS", "EDUCATION_LEVEL", "LANGUAGE", "FARMING_TYPE", "SOURCE_OF_INCOME")


def renamed():
    """(list_id, old, new) rows of the migration's code table."""
    block = MIGRATION.read_text(encoding="utf-8").split("INSERT INTO gen1_codes")[1].split(";")[0]
    return re.findall(r"\('([A-Z_]+)', '([^']+)', '([^']+)'\)", block)


def columns():
    block = MIGRATION.read_text(encoding="utf-8").split("INSERT INTO gen1_columns VALUES")[1].split(";")[0]
    return set(re.findall(r"\('(\w+)', '(\w+)', '([A-Z_]+)'\)", block))


def test_the_migration_moves_the_farmer_copy_and_disease_in_every_table():
    assert {("farmers", "farming_type", "FARMING_TYPE"), ("farmers", "income_sources", "SOURCE_OF_INCOME"),
            ("health_events", "disease_type", "LIVESTOCK_DISEASE"),
            ("vital_events", "disease_type", "LIVESTOCK_DISEASE")} <= columns()
    assert ("GENDER", "MALE", "Male") in renamed() and ("FARMING_TYPE", "CROP", "crop_farming") in renamed()
    assert ("EDUCATION_LEVEL", "BASIC", "basic") in renamed()
    # Animal sex is LIVESTOCK_SEX, not GENDER, and livestock_system is no farming type: neither is converted.
    text = MIGRATION.read_text(encoding="utf-8")
    assert "g2p_register_animals" not in text and "041a9f79-2142-548a-a15b-a4c76fc9f6f7" not in text
    assert "livestock_system" not in {c for _, c, _ in columns()}


def test_the_farmer_lists_move_as_the_farmer_registry_moves_them():
    moved = {lst for lst, _, _ in renamed()}
    assert moved == set(FARMER_LISTS) | {"LIVESTOCK_DISEASE"}


def test_odk_writes_no_disease_code_the_migration_replaces():
    template = (ROOT / "templates" / "odk_to_livestock_intake.j2").read_text(encoding="utf-8")
    written = set(re.findall(r"'\w+': '(LIVESTOCK_DISEASE_\w+|[a-z_]+)'", template.split("{% set disease_map")[1].split("} %}")[0]))
    old = {o for list_id, o, _ in renamed() if list_id == "LIVESTOCK_DISEASE"}
    assert written and not written & old
    assert {n for list_id, _, n in renamed() if list_id == "LIVESTOCK_DISEASE"} <= written
