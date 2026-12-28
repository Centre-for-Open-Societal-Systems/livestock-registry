"""Fields with a fixed format show an example before anything is typed (ear tag, mobile numbers, IDs)."""
import importlib.util
import json
import re
from pathlib import Path

from seed_rows import rows, sections, widgets

RULES = (Path(__file__).resolve().parents[1] / "src/openg2p_registry_livestock_extension"
         / "register_domain/services/identifier_rules.py")
FORMAT_FIELD = re.compile(r"(?:new_)?ear_tag_id|(?:surveyor_|supervisor_)?mobile_number|farmer_id|fayda_fan_id")


def _field(widget):
    path = widget.get("widget-data-path")
    return widget.get("column-key") or (path.split(".")[-1] if isinstance(path, str) else None) or widget.get("widget-id")


def _editable_format_widgets():
    for section_id, schema in sections().items():
        for widget in widgets(schema):
            field = _field(widget)
            if field and FORMAT_FIELD.fullmatch(field) and widget.get("widget-readonly") is not True:
                yield section_id, field, widget


def test_every_editable_format_field_shows_an_example():
    found = list(_editable_format_widgets())
    assert {"ear_tag_id", "new_ear_tag_id", "surveyor_mobile_number", "supervisor_mobile_number",
            "mobile_number", "farmer_id", "fayda_fan_id"} <= {field for _, field, _ in found}
    for section_id, field, widget in found:
        assert (widget.get("widget-data-placeholder") or "").strip(), (section_id, field)


def test_the_examples_pass_the_checks_they_describe():
    spec = importlib.util.spec_from_file_location("identifier_rules", RULES)
    rules = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rules)
    for _, field, widget in _editable_format_widgets():
        hint = widget["widget-data-placeholder"]
        if not hint.startswith("e.g. "):
            continue
        for example in hint.removeprefix("e.g. ").split(" or "):
            if "ear_tag" in field:
                assert rules.EAR_TAG_PATTERN.match(example), (field, example)
            elif "mobile" in field:
                assert rules.is_mobile_number(example), (field, example)
            elif field == "fayda_fan_id":
                assert re.fullmatch(r"[0-9](?:\s*[0-9]){15}", example), (field, example)


def test_a_widget_names_its_placeholder_once():
    for row in rows("g2p_register_sections"):
        text = row.get("section_ui_schema") or ""
        json.loads(text, object_pairs_hook=lambda pairs: _no_repeat(pairs, row["section_id"]))


def _no_repeat(pairs, section_id):
    keys = [key for key, _ in pairs]
    assert len(keys) == len(set(keys)), (section_id, keys)
    return dict(pairs)
