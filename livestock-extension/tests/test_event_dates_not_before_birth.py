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


def run(coro):
    return asyncio.run(coro)


def checked(record, *fields, born=BORN):
    with patch.object(utils, "get_animal_species_and_birth_date", AsyncMock(return_value=("CATTLE", born))) as lookup:
        run(utils.validate_dates_not_before_birth(record, *fields))
    return lookup


@pytest.mark.parametrize("field, label", [
    ("date_onset", "Date of onset"),
    ("date_resolution", "Date of resolution"),
    ("event_date", "Event date"),
    ("breeding_date", "Breeding date"),
    ("pregnancy_confirmation_date", "Pregnancy confirmation date"),
    ("vaccination_date", "Vaccination date"),
])
def test_a_date_before_the_birth_is_refused_with_its_label_and_the_birth_date(field, label):
    with pytest.raises(G2PRegistryException) as refused:
        checked({"ear_tag_id": "ET0000000013", field: "2025-03-09"}, field)
    assert f"{label} cannot be before the animal's date of birth (10/03/2025)" in refused.value.message


@pytest.mark.parametrize("value", ["2025-03-10", "2025-03-11", None, ""])
def test_the_birth_day_itself_a_later_day_or_a_blank_date_passes(value):
    checked({"ear_tag_id": "ET0000000013", "date_onset": value}, "date_onset")


def test_an_animal_with_no_date_of_birth_on_file_is_not_checked():
    checked({"ear_tag_id": "ET0000000013", "date_onset": "1999-01-01"}, "date_onset", born=None)


def test_a_row_without_an_ear_tag_or_any_date_does_not_look_the_animal_up():
    assert not checked({"date_onset": "2025-01-01"}, "date_onset").await_count
    assert not checked({"ear_tag_id": "ET0000000013"}, "date_onset").await_count


def test_every_filled_date_is_checked_not_only_the_first():
    with pytest.raises(G2PRegistryException, match="Date of resolution cannot be before"):
        checked({"ear_tag_id": "ET0000000013", "date_onset": "2025-04-01", "date_resolution": "2025-02-01"},
                "date_onset", "date_resolution")


def test_a_retag_date_before_the_birth_is_refused():
    with pytest.raises(G2PRegistryException, match=r"Date of retagging cannot be before .*\(10/03/2025\)"):
        utils.check_dates_not_before_birth({"retag_date": "2025-01-01"}, ("retag_date",), BORN)
    utils.check_dates_not_before_birth({"retag_date": "2025-03-10"}, ("retag_date",), BORN)


@pytest.mark.parametrize("service, call", [
    ("health_event", 'await validate_dates_not_before_birth(record, "date_onset", "date_resolution")'),
    ("vital_event", 'await validate_dates_not_before_birth(record, "event_date", "date_onset", "date_resolution")'),
    ("breeding", 'await validate_dates_not_before_birth(record, "breeding_date", "pregnancy_confirmation_date")'),
    ("vaccination", 'await validate_dates_not_before_birth(record, "vaccination_date")'),
    ("retagging", 'check_dates_not_before_birth(record, ("retag_date",), parse_date(animal.date_of_birth))'),
])
def test_each_event_section_checks_its_dates_against_the_date_of_birth(service, call):
    source = (SOURCES / f"g2p_register_domain_service_{service}.py").read_text(encoding="utf-8")
    assert call in source
