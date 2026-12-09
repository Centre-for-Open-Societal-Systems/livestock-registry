"""Register names (register_subject) have display text, so the portal finds their message keys."""
import os
import re
from pathlib import Path

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
ZZ = Path(__file__).resolve().parents[1] / "src" / PACKAGE / "meta_data" / "zz-oan"
FILE = ZZ / "94_register_subject_translations.sql"


def _sql() -> str:
    return " ".join(re.sub(r"^\s*--.*$", "", FILE.read_text(encoding="utf-8"), flags=re.M).split())


def test_every_register_subject_becomes_a_key_with_itself_as_text():
    sql = _sql()
    assert 'jsonb_object_agg(s.subject, s.subject)' in sql
    assert 'FROM "public"."g2p_register_definitions"' in sql
    assert 'UPDATE "public"."registry_languages" SET "domain_translation"' in sql


def test_a_language_keeps_its_own_text():
    # The existing translations are on the right of ||, so they win.
    assert re.search(r"\|\| COALESCE\(\"domain_translation\"::jsonb, '\{\}'::jsonb\)\)::json", _sql())


def test_runs_after_every_file_that_sets_register_subject():
    # A file that assigns register_subject; one that only reads it (96_...) may run later.
    sets_subject = re.compile(r'"register_subject"\s*=')
    for path in ZZ.glob("*.sql"):
        if path != FILE and sets_subject.search(path.read_text(encoding="utf-8")):
            assert path.name < FILE.name, path.name
