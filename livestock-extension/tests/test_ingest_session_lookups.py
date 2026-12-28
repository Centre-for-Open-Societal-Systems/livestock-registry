"""The animal lookups read through the saving session, so an ODK or File Import
submission (saved in one transaction, animals first) gets the same date-of-birth
and deceased checks as the staff portal. Also: a pregnancy is confirmed on or
after the breeding date, and an animal entered as already dead was born before
today."""

import asyncio
import importlib
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

SERVICES = "openg2p_registry_livestock_extension.register_domain.services."
utils = importlib.import_module(SERVICES + "domain_validation_utils")
animal = importlib.import_module(SERVICES + "g2p_register_domain_service_animal")
breeding = importlib.import_module(SERVICES + "g2p_register_domain_service_breeding")
local_today = importlib.import_module(SERVICES + "local_date").local_today


def with_saving_session(db, coroutine_function):
    async def run():
        token = utils.ingest_session.set(db)
        try:
            return await coroutine_function()
        finally:
            utils.ingest_session.reset(token)

    return asyncio.run(run())


def test_read_session_uses_the_saving_session():
    db = object()

    async def opened():
        async with utils.read_session() as session:
            return session

    assert with_saving_session(db, opened) is db


def test_the_animal_lookup_sees_an_animal_flushed_in_the_saving_session():
    db = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(first=lambda: ("CATTLE", "2020-03-10"))))
    column = SimpleNamespace(is_not=lambda _: True)
    model = SimpleNamespace(species=column, date_of_birth=column, created_at=SimpleNamespace(desc=lambda: None))

    with patch.object(utils, "_animal_models", return_value=(model, model)), \
            patch.object(utils, "animal_identified_by", return_value=True), \
            patch("sqlalchemy.and_", return_value=True), patch("sqlalchemy.select") as select:
        select.return_value.where.return_value.order_by.return_value.limit.return_value = "query"
        found = with_saving_session(db, lambda: utils.get_animal_species_and_birth_date("ET9912280001"))
    assert found == ("CATTLE", utils.parse_date("2020-03-10"))
    db.execute.assert_awaited_once_with("query")


def breeding_dates(record):
    service = object.__new__(breeding.G2PRegisterDomainServiceBreeding)
    service._validate_date_order(record, "breeding_date", "expected_calving_date", "pregnancy_confirmation_date")


def test_a_pregnancy_confirmed_before_the_breeding_is_refused():
    with pytest.raises(G2PRegistryException, match="Pregnancy confirmation date must not be before breeding date"):
        breeding_dates({"breeding_date": "2026-01-10", "pregnancy_confirmation_date": "2025-12-01"})


def test_an_expected_calving_before_the_breeding_is_still_refused():
    with pytest.raises(G2PRegistryException, match="Expected calving date must not be before breeding date"):
        breeding_dates({"breeding_date": "2026-01-10", "expected_calving_date": "2025-12-01"})


@pytest.mark.parametrize("record", [
    {"breeding_date": "2026-01-10", "pregnancy_confirmation_date": "2026-01-10"},
    {"breeding_date": "2026-01-10", "pregnancy_confirmation_date": "2026-03-01", "expected_calving_date": "2026-10-20"},
    {"pregnancy_confirmation_date": "2026-03-01"},
])
def test_dates_on_or_after_the_breeding_pass(record):
    breeding_dates(record)


def birth_rules(record):
    service = object.__new__(animal.G2PRegisterDomainServiceAnimal)
    service._validate_registration_not_before_birth(record)


def test_a_deceased_animal_born_today_is_refused():
    today = local_today().isoformat()
    with pytest.raises(G2PRegistryException, match="deceased animal's date of birth must be before today"):
        birth_rules({"health_status": "DECEASED", "date_of_birth": today, "registration_date": today})


def test_registration_before_birth_is_still_refused():
    with pytest.raises(G2PRegistryException, match=r"Registration date cannot be before .* \(10/03/2020\)"):
        birth_rules({"date_of_birth": "2020-03-10", "registration_date": "2020-01-01"})


@pytest.mark.parametrize("record", [
    {"health_status": "DECEASED", "date_of_birth": (local_today() - timedelta(days=1)).isoformat()},
    {"health_status": "HEALTHY", "date_of_birth": local_today().isoformat()},
    {"health_status": "DECEASED"},
])
def test_other_animals_pass(record):
    birth_rules(record)
