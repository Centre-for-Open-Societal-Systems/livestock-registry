"""Fixed dropdown option labels and register list page names have display text, so
the portal finds their message keys (no MISSING_MESSAGE, and the Livestock list
page is titled "Livestock records", not "livestock")."""
import json

from seed_rows import rows, sections, widgets


def option_labels():
    found = set()
    for schema in sections().values():
        for widget in widgets(schema):
            source = widget.get("widget-data-source") or {}
            found |= {o["label"] for o in source.get("options") or [] if "." not in o["label"]}
    return found


def test_every_option_label_has_text_in_every_language():
    labels = option_labels()
    assert labels
    for row in rows("registry_languages"):
        shown = {**json.loads(row["domain_translation"] or "{}"), **json.loads(row.get("core_translation") or "{}")}
        assert not [label for label in labels if label not in shown], row["language_code"]


def test_the_livestock_list_page_is_titled():
    for row in rows("registry_languages"):
        if row["language_code"] == "en":
            assert json.loads(row["domain_translation"])["livestock"] == "Livestock records"
