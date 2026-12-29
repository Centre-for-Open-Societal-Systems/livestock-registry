"""No event of an animal is dated before the animal was born: the health event, vital event, breeding,
vaccination and ear tag replacement dates are refused when they fall before the animal's date of birth."""

import asyncio
import importlib
import os
import pathlib
from datetime import date
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
SERVICES = PACKAGE + ".register_domain.services."
utils = importlib.import_module(SERVICES + "domain_validation_utils")
SOURCES = ROOT / "livestock-extension" / "src" / "openg2p_registry_livestock_extension" / "register_domain" / "services"
BORN = date(2025, 3, 10)


def filled(record, born=BORN):
    """fill_species_and_age_from_animal for an animal born on `born`, the row as it is afterwards."""
    with patch.object(utils, "get_animal_species_and_birth_date", AsyncMock(return_value=("CATTLE", born))):
        asyncio.run(utils.fill_species_and_age_from_animal(record))
    return record


@pytest.mark.parametrize("field, label", [
    ("date_onset", "Date of onset"),
    ("date_resolution", "Date of resolution"),
    ("event_date", "Event date"),
    ("breeding_date", "Breeding date"),
    ("pregnancy_confirmation_date", "Pregnancy confirmation date"),
])
def test_an_event_date_before_the_birth_is_refused_with_its_label_and_the_birth_date(field, label):
    with pytest.raises(G2PRegistryException) as refused:
        filled({"ear_tag_id": "ET0000000013", field: "2025-03-09"})
    assert f"{label} cannot be before the animal's date of birth (10/03/2025)" in refused.value.message


@pytest.mark.parametrize("value", ["2025-03-10", "2025-03-11", None, ""])
def test_the_birth_day_itself_a_later_day_or_a_blank_date_passes_and_the_row_is_still_filled(value):
    record = filled({"ear_tag_id": "ET0000000013", "date_onset": value, "date_resolution": value})
    assert record["species"] == "CATTLE" and record["age"]


def test_an_animal_with_no_date_of_birth_on_file_is_not_checked():
    assert filled({"ear_tag_id": "ET0000000013", "date_onset": "1999-01-01"}, born=None)["species"] == "CATTLE"


def test_every_filled_date_is_checked_not_only_the_first():
    with pytest.raises(G2PRegistryException, match="Date of resolution cannot be before"):
        filled({"ear_tag_id": "ET0000000013", "date_onset": "2025-04-01", "date_resolution": "2025-02-01"})


def test_a_retag_date_before_the_birth_is_refused():
    with pytest.raises(G2PRegistryException, match=r"Date of retagging cannot be before .*\(10/03/2025\)"):
        utils.check_dates_not_before_birth({"retag_date": "2025-01-01"}, ("retag_date",), BORN)
    utils.check_dates_not_before_birth({"retag_date": "2025-03-10"}, ("retag_date",), BORN)


@pytest.mark.parametrize("service", ["health_event", "vital_event", "breeding", "vaccination"])
def test_each_event_section_fills_the_row_from_its_animal_so_its_dates_are_checked(service):
    source = (SOURCES / f"g2p_register_domain_service_{service}.py").read_text(encoding="utf-8")
    assert "await fill_species_and_age_from_animal(record)" in source


def test_vaccination_keeps_its_own_check_and_retagging_checks_its_date():
    vaccination = (SOURCES / "g2p_register_domain_service_vaccination.py").read_text(encoding="utf-8")
    assert "Vaccination date cannot be before the animal's date of birth" in vaccination
    retagging = (SOURCES / "g2p_register_domain_service_retagging.py").read_text(encoding="utf-8")
    assert 'check_dates_not_before_birth(record, ("retag_date",), parse_date(animal.date_of_birth))' in retagging


breeding = importlib.import_module(SERVICES + "g2p_register_domain_service_breeding").G2PRegisterDomainServiceBreeding
BREEDING_DATES = ("pregnancy_confirmation_date", "expected_calving_date")


@pytest.mark.parametrize("field, label", [("pregnancy_confirmation_date", "Pregnancy confirmation date"),
                                          ("expected_calving_date", "Expected calving date")])
def test_a_pregnancy_is_not_confirmed_and_a_calf_not_expected_before_the_breeding(field, label):
    with pytest.raises(G2PRegistryException, match=f"{label} must not be before breeding date"):
        breeding._validate_date_order(None, {"breeding_date": "2026-05-10", field: "2026-05-09"},
                                      "breeding_date", *BREEDING_DATES)


@pytest.mark.parametrize("value", ["2026-05-10", "2026-06-20", None, ""])
def test_the_breeding_day_a_later_day_or_a_blank_date_passes(value):
    record = {"breeding_date": "2026-05-10", "pregnancy_confirmation_date": value, "expected_calving_date": value}
    breeding._validate_date_order(None, record, "breeding_date", *BREEDING_DATES)
    breeding._validate_date_order(None, {"pregnancy_confirmation_date": "2020-01-01"}, "breeding_date", *BREEDING_DATES)


def test_breeding_checks_both_dates_against_the_breeding_date():
    source = (SOURCES / "g2p_register_domain_service_breeding.py").read_text(encoding="utf-8")
    assert '_validate_date_order(record, "breeding_date", "pregnancy_confirmation_date", "expected_calving_date")' in source
