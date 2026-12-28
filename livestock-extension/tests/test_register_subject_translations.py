"""Register names (register_subject) have display text, so the portal finds their message keys."""
import json

from seed_rows import rows


def test_every_register_subject_has_text_in_every_language():
    subjects = {r["register_subject"] for r in rows("g2p_register_definitions") if r["register_subject"]}
    assert subjects
    for row in rows("registry_languages"):
        shown = json.loads(row["domain_translation"])
        assert not [s for s in subjects if not shown.get(s)], row["language_code"]
