"""Farmer ID and Fayda Alias Number formats; the Farmer ID links, a Fayda Alias Number is optional."""
import importlib
import os

import pytest

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
p = importlib.import_module(PACKAGE + ".register_domain.services.identifier_rules")
FAN = "0012345678901234"
FIN = "001234567890"


@pytest.mark.parametrize("value", [None, 1, "fr-000000000001", "FR-000000001", "FR-00000000001", "FR-0000000001\nextra",
                                   "FR-0000000000001", "FR-" + "١" * 12])
def test_invalid_farmer_ids_are_refused(value):
    assert p.normalize_farmer_id(value) is None


@pytest.mark.parametrize("value", ["FR-0000000001", "FR-1234567890", "FR-3456789012"])
def test_ten_digit_farmer_ids_are_kept_exactly_as_given(value):
    assert p.normalize_farmer_id(value) == value
    assert p.normalize_farmer_id(" " + value + " ") == value


def test_fan_keeps_leading_zeros_and_drops_display_spaces():
    assert p.normalize_uid("0012 3456 7890 1234") == FAN


@pytest.mark.parametrize("value", [None, 1, 1.0, "1" * 12, "1" * 17, "1" * 15 + "x"])
def test_fan_refuses_a_fin_numbers_and_other_digits(value):
    assert p.normalize_uid(value) is None


@pytest.mark.parametrize("value", [None, 1, FAN, "1" * 11])
def test_fin_must_be_exactly_twelve_ascii_digits(value):
    assert p.normalize_fin(value) is None
    assert p.normalize_fin(" " + FIN + " ") == FIN
