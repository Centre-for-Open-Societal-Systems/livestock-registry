"""Expected calving/kidding date = breeding date + the species' gestation
period from Master Data (E2E TC58)."""
import asyncio
import importlib
import json
import re
from pathlib import Path
from unittest.mock import patch

import pytest
from seed_rows import sections, widgets

pytest.importorskip("openg2p_registry_core")

PACKAGE = "openg2p_registry_livestock_extension"
breeding = importlib.import_module(PACKAGE + ".register_domain.services.g2p_register_domain_service_breeding")
master_data_lists = importlib.import_module(PACKAGE + ".master_data_lists")


# Placeholder gestation periods for the test only; the real values live in the
# Master Data LIVESTOCK_SPECIES list.
SPECIES = {"CATTLE": {"gestation_days": 283}, "GOATS": {"gestation_days": 150}, "POULTRY": {}}


def populate(record):
    async def attributes(list_code, value_id):
        assert list_code == "LIVESTOCK_SPECIES"
        return dict(SPECIES.get(value_id, {}))

    service = object.__new__(breeding.G2PRegisterDomainServiceBreeding)
    with patch.object(master_data_lists, "value_attributes", attributes):
        asyncio.run(service._populate_expected_calving_date(record))
    return record.get("expected_calving_date")


def test_the_date_is_the_breeding_date_plus_the_gestation_period():
    assert populate({"species": "CATTLE", "breeding_date": "2026-03-01"}) == "2026-12-09"
    assert populate({"species": "GOATS", "breeding_date": "2026-03-01"}) == "2026-07-29"


def test_a_derived_date_replaces_the_submitted_one():
    assert populate({"species": "CATTLE", "breeding_date": "2026-03-01", "expected_calving_date": "2026-05-01"}) == "2026-12-09"


def test_without_a_gestation_period_the_entered_date_is_kept():
    assert populate({"species": "POULTRY", "breeding_date": "2026-03-01", "expected_calving_date": "2026-05-01"}) == "2026-05-01"
    assert populate({"species": "OTHER", "breeding_date": "2026-03-01"}) is None


def test_nothing_is_derived_without_a_breeding_date_or_species():
    assert populate({"species": "CATTLE"}) is None
    assert populate({"breeding_date": "2026-03-01"}) is None


def test_the_dialog_previews_the_date():
    found = [column for schema in sections().values() for widget in widgets(schema)
             for column in widget.get("widget-data-columns", [])
             if column["column-key"] == "expected_calving_date"]
    assert found
    for column in found:
        assert column["widget"] == "oan-next-due-date"
        offset = column["widget-date-offset"]
        assert (offset["baseField"], offset["optionsField"], offset["changeable"]) == ("breeding_date", "species", True)
        # The same periods as the ODK form.
        assert offset["days"] == {"CATTLE": 283, "GOATS": 150, "SHEEP": 150, "CAMELS": 390, "HORSE": 340, "DONKEY": 340,
                                  "MULE": 340, "EQUINES": 340, "POULTRY": 21}
