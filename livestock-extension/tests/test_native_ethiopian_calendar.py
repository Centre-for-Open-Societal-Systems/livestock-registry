"""Entered dates are Gregorian; the adjacent Ethiopian value is display-only."""
import json
from pathlib import Path

from seed_rows import sections, widgets

ROOT = Path(__file__).resolve().parents[2]


def date_widgets():
    return [w for schema in sections().values() for w in widgets(schema)
            if w.get("widget") in {"date", "oan-next-due-date", "oan-suggested-date"}]


def twin_for(source, schema_widgets):
    if source.get("column-key"):
        key = f"{source['column-key']}_ec"
        return next((w for w in schema_widgets if w.get("widget") == "oan-ethiopian-twin"
                     and w.get("column-key") == key), None)
    key = f"{source.get('widget-id')}_ethiopian_twin"
    return next((w for w in schema_widgets if w.get("widget") == "oan-ethiopian-twin"
                 and w.get("widget-id") == key), None)


def test_staff_ui_is_built_on_the_pinned_platform_with_native_calendar_support():
    assert json.loads((ROOT / "ui/staff-ui/deps.json").read_text())["ref"] == "29d2a2397ef9fa09308561e15ae9aa444a4fcd7c"


def test_no_overlay_replaces_the_native_date_widget():
    overrides = ROOT / "ui/staff-ui/overrides/src"
    for path in overrides.rglob("*.ts*"):
        text = path.read_text(encoding="utf-8")
        assert "register({ widget: 'date'" not in text, path
        assert "EthiopianDateInput" not in text, path


def test_each_editable_date_is_gregorian_and_has_a_display_only_twin():
    editable = [w for w in date_widgets() if w.get("widget-readonly") is not True]
    assert len(editable) == 15
    for source in editable:
        assert source.get("widget-data-format", {}).get("calendar") == "gregory"
        schema_widgets = list(widgets(sections()[next(
            section_id for section_id, schema in sections().items() if source in list(widgets(schema))
        )]))
        twin = twin_for(source, schema_widgets)
        assert twin is not None, source
        assert twin.get("widget-gregorian-field") == (source.get("column-key") or source.get("widget-data-path")), source
        assert twin.get("widget-label") == f"{source['widget-label']} (Ethiopian calendar)", source
        assert twin.get("widget-readonly") is True, source
        assert twin.get("widget-required") is False, source
        assert twin.get("widget-twin-save") is False, source
        assert "widget-data-path" not in twin, source
        if source.get("column-key"):
            assert twin.get("column-visible-in-table") is False, source
        show_actions = [a for a in (source.get("widget-data-options") or {}).get("actions", []) if a.get("action") == "show"]
        assert (twin.get("widget-data-options") or {}).get("actions", []) == show_actions, source
        assert not (twin.get("widget-data-options") or {}).get("minDate")
        assert not (twin.get("widget-data-options") or {}).get("maxDate")


def test_system_and_summary_dates_do_not_keep_an_ethiopian_only_display():
    all_widgets = [w for schema in sections().values() for w in widgets(schema)]
    applied_on = next(w for w in all_widgets if w.get("column-key") == "applied_on")
    assert applied_on.get("widget-readonly") is True
    assert "calendar" not in applied_on.get("widget-data-format", {})
    registration_section = sections()["livestock_farmer_livestock_records_section_01"]
    registration_columns = list(widgets(registration_section))
    registration = next(w for w in registration_columns if w.get("column-key") == "registration_date")
    assert registration.get("widget-data-format", {}).get("calendar") == "gregory"
    assert not any(w.get("widget-gregorian-field") == "registration_date"
                   for w in registration_columns)


def test_date_entry_guard_and_twin_are_registered():
    source = (ROOT / "ui/staff-ui/overrides/src/oan/widgets/register.ts").read_text(encoding="utf-8")
    provider = (ROOT / "ui/staff-ui/overrides/src/shared/widgets/RegistryWidgetProvider.tsx").read_text(encoding="utf-8")
    assert "oan-ethiopian-twin" in source
    assert "installDateEntry" in provider
    assert "translateValidationAction" in provider


def test_field_labels_and_full_date_messages_exist_without_the_generic_key():
    domain = json.loads((ROOT / "translation/domain.json").read_text(encoding="utf-8"))
    labels = {
        widget["widget-label"]
        for schema in sections().values()
        for widget in widgets(schema)
        if widget.get("widget") == "oan-ethiopian-twin"
    }
    assert labels
    assert all(domain[label] == label for label in labels)
    assert "ethiopian_date" not in domain
    language_seed = (ROOT / "livestock-extension/src/openg2p_registry_livestock_extension/meta_data/registry-configurations/registry_languages.sql").read_text(encoding="utf-8")
    assert "'ethiopian_date'" not in language_seed
    assert all(f"'{label}'" in language_seed for label in labels)
    assert "WHEN 'ti' THEN 'ምሉእ ዕለት ኣእትዉ'" in language_seed
