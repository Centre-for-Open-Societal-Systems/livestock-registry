"""Farmer ID and Fayda ID formats; the Farmer ID links, a Fayda ID is optional."""
import importlib
import os

import pytest

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
p = importlib.import_module(PACKAGE + ".farmer_reference.profile")
FARMER = "FR-000000000001"
FAN = "0012345678901234"
FIN = "001234567890"


@pytest.mark.parametrize("value", [None, 1, "fr-000000000001", "FR-000000001", "FR-00000000001", "FR-0000000001\nextra",
                                   "FR-0000000000001", "FR-" + "١" * 12, "FR-" + "١" * 10])
def test_invalid_farmer_ids_are_refused(value):
    with pytest.raises(p.FarmerReferenceError):
        p.normalize_farmer_id(value)


@pytest.mark.parametrize("value", ["FR-0000000001", "FR-1234567890", "FR-000000000001", "FR-123456789012"])
def test_ten_and_twelve_digit_farmer_ids_are_kept_exactly_as_given(value):
    assert p.normalize_farmer_id(value) == value
    assert p.normalize_farmer_id(" " + value + " ") == value


def test_fan_keeps_leading_zeros_and_drops_display_spaces():
    assert p.normalize_uid("0012 3456 7890 1234") == FAN


@pytest.mark.parametrize("value", [None, 1, 1.0, "1" * 12, "1" * 17, "١" * 16, "1" * 15 + "x"])
def test_fan_refuses_a_fin_numbers_and_other_digits(value):
    with pytest.raises(p.FarmerReferenceError):
        p.normalize_uid(value)


@pytest.mark.parametrize("value", [None, 1, FAN, "1" * 11, "１２３４５６７８９０１２"])
def test_fin_must_be_exactly_twelve_ascii_digits(value):
    with pytest.raises(p.FarmerReferenceError):
        p.normalize_fin(value)
    assert p.normalize_fin(" " + FIN + " ") == FIN


def test_a_farmer_id_alone_is_a_complete_identity():
    assert p.intake_identity({"farmer_id": FARMER, "fayda_fan_id": "", "fayda_fin": None}) == {"farmer_id": FARMER}


def test_fin_and_fan_stay_separate_alternatives():
    assert p.intake_identity({"fayda_fin": FIN}) == {"fayda_fin": FIN}
    assert p.intake_identity({"farmer_id": FARMER, "fayda_fan_id": " 0012 3456 7890 1234"}) == {
        "farmer_id": FARMER, "fayda_fan_id": FAN}
    for record in ({}, {"fayda_fin": FAN}, {"fayda_fan_id": FIN}):
        with pytest.raises(p.FarmerReferenceError):
            p.intake_identity(record)


def test_every_declared_id_must_match_the_registry_record():
    actual = {"farmer_id": FARMER, "fayda_fin": FIN, "fayda_fan_id": FAN}
    assert p.matches_declared_identity({"farmer_id": FARMER}, actual)
    assert p.matches_declared_identity({"fayda_fin": FIN}, actual)
    assert not p.matches_declared_identity({"fayda_fin": "009999999999"}, actual)
    assert not p.matches_declared_identity({"farmer_id": "FR-999999999999", "fayda_fin": FIN}, actual)


def test_draft_fields_are_normalized_only_when_present():
    row = {"farmer_id": " " + FARMER, "fayda_fan_id": "", "fayda_fin": None}
    p.validate_identity_fields(row)
    assert row == {"farmer_id": FARMER, "fayda_fan_id": "", "fayda_fin": None}
    with pytest.raises(p.FarmerReferenceError):
        p.validate_identity_fields({"fayda_fin": "12"})
