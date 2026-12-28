"""G2R-843: a weight below 1 kg showed as 0.

The staff UI number widget shows a value with `decimalPlaces` digits after the point, 0 when the format
does not say, and saves it rounded to `decimalPlaces` (2 when not said). So every decimal number field
names its places; the weights keep grams (3 places).
"""
from seed_rows import sections, widgets


def _decimal_widgets():
    for section_id, schema in sections().items():
        for widget in widgets(schema):
            fmt = widget.get("widget-data-format")
            if isinstance(fmt, dict) and fmt.get("numericType") == "decimal":
                yield section_id, widget.get("column-key") or widget.get("widget-data-path"), fmt


def test_every_decimal_number_field_names_its_decimal_places():
    found = list(_decimal_widgets())
    assert found
    for section_id, field, fmt in found:
        assert "decimalPlaces" in fmt, (section_id, field)


def test_weights_keep_grams():
    places = {field: fmt["decimalPlaces"] for _, field, fmt in _decimal_widgets()}
    assert places["weight"] == 3
    assert places["offspring_weight"] == 3
