"""Fixed dropdown option labels and register list page names have display text, so
the portal finds their message keys (no MISSING_MESSAGE, and the Livestock list
page is titled "Livestock records", not "livestock")."""
import json
import os
import re
from pathlib import Path
from uuid import uuid4

import pytest

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
ZZ = Path(__file__).resolve().parents[1] / "src" / PACKAGE / "meta_data" / "zz-oan"
FILE = ZZ / "96_option_label_translations.sql"
URL = os.environ.get("FARMER_TEST_DATABASE_URL", "")


def _sql() -> str:
    return " ".join(re.sub(r"^\s*--.*$", "", FILE.read_text(encoding="utf-8"), flags=re.M).split())


def test_a_language_keeps_its_own_text():
    sql = _sql()
    # Existing domain translations are on the right of ||, so they win ...
    assert re.search(r"\|\| COALESCE\(l\.\"domain_translation\"::jsonb, '\{\}'::jsonb\)\)::json", sql)
    # ... and a key the language's core translations have is not added at all.
    assert "NOT (COALESCE(l.\"core_translation\"::jsonb, '{}'::jsonb) ? key)" in sql
    assert "key NOT LIKE '%.%'" in sql


def test_runs_after_the_files_that_set_labels_and_subjects_and_before_the_last_one():
    for path in ZZ.glob("*.sql"):
        if path == FILE:
            continue
        text = path.read_text(encoding="utf-8")
        if '"register_subject"' in text or '"label": ' in text:
            assert path.name < FILE.name, path.name
    assert sorted(path.name for path in ZZ.glob("*.sql"))[-1] == "98_ethiopian_dates.sql"


@pytest.mark.skipif(not URL.startswith("postgresql"), reason="Requires disposable PostgreSQL")
def test_on_postgresql_options_and_list_pages_get_keys_and_nothing_is_overwritten():
    sqlalchemy = pytest.importorskip("sqlalchemy")
    pytest.importorskip("psycopg2")
    url = URL.replace("+asyncpg", "+psycopg2")
    schema = "option_labels_" + uuid4().hex
    control = sqlalchemy.create_engine(url)
    with control.begin() as conn:
        conn.execute(sqlalchemy.text(f'CREATE SCHEMA "{schema}"'))
    db = sqlalchemy.create_engine(url, connect_args={"options": f"-csearch_path={schema}"})
    section = {"panels": [{"widgets": [{"widget": "dialog-table", "widget-data-columns": [
        {"column-key": "action_type", "widget-data-source": {"type": "static", "options": [
            {"label": "Create", "value": "CREATE"}, {"label": "Update", "value": "UPDATE"},
            {"label": "Mr.", "value": "MR"}]}},
        {"column-key": "sex", "widget-data-source": {"type": "static", "options": [
            {"label": "Male", "value": "M"}, {"label": "Ja", "value": "Y"}]}},
        {"column-key": "species", "widget-data-source": {"type": "attribute", "attribute_id": "LIVESTOCK_SPECIES"}},
    ]}]}]}
    try:
        with db.begin() as conn:
            conn.execute(sqlalchemy.text('CREATE TABLE g2p_register_sections (section_ui_schema JSON)'))
            conn.execute(sqlalchemy.text('CREATE TABLE g2p_register_definitions (register_mnemonic VARCHAR, register_subject VARCHAR)'))
            conn.execute(sqlalchemy.text('CREATE TABLE registry_languages (language_id VARCHAR, core_translation JSON, domain_translation JSON)'))
            conn.execute(sqlalchemy.text("INSERT INTO g2p_register_sections VALUES (CAST(:s AS JSON))"), {"s": json.dumps(section)})
            conn.execute(sqlalchemy.text("INSERT INTO g2p_register_definitions VALUES ('Livestock', 'Livestock records'), ('Farmer', 'Farmers')"))
            conn.execute(sqlalchemy.text(
                "INSERT INTO registry_languages VALUES ('en', NULL, CAST(:d AS JSON)), "
                "('am', CAST(:c AS JSON), NULL)"), {"d": json.dumps({"farmer": "Farmer"}), "c": json.dumps({"Ja": "ጃ"})})
            sql = FILE.read_text(encoding="utf-8").replace('"public".', "")
            conn.execute(sqlalchemy.text(sql))
            first = dict(conn.execute(sqlalchemy.text("SELECT language_id, domain_translation::text FROM registry_languages")).all())
            conn.execute(sqlalchemy.text(sql))
            second = dict(conn.execute(sqlalchemy.text("SELECT language_id, domain_translation::text FROM registry_languages")).all())
        en, am = json.loads(first["en"]), json.loads(first["am"])
        assert en == {"Create": "Create", "Update": "Update", "Male": "Male", "Ja": "Ja",
                      "livestock": "Livestock records", "farmer": "Farmer"}
        # The core translation of "Ja" stays in charge for that language.
        assert "Ja" not in am and am["Create"] == "Create"
        assert first == second
    finally:
        db.dispose()
        with control.begin() as conn:
            conn.execute(sqlalchemy.text(f'DROP SCHEMA "{schema}" CASCADE'))
        control.dispose()
