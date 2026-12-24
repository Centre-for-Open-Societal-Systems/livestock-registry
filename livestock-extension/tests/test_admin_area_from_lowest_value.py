"""A record that carries only the chosen place gets its four levels from Master Data."""

import asyncio
import importlib
from types import SimpleNamespace

import pytest

pytest.importorskip("openg2p_registry_core")
from catalogue_master_data import master_data as catalogue  # noqa: E402

PACKAGE = "openg2p_registry_livestock_extension"
lists = importlib.import_module(f"{PACKAGE}.master_data_lists")
sync = importlib.import_module(f"{PACKAGE}.register_domain.services.admin_area_sync")

GEOGRAPHY = {
    "ET": ("country", "Ethiopia", None),
    "ET04": ("region", "Oromia", "ET"),
    "ET0401": ("zone", "East Shewa", "ET04"),
    "ET040101": ("woreda", "Adama", "ET0401"),
    "ET04010101": ("kebele", "Dire Arerti", "ET040101"),
}


def make_row(**kwargs):
    base = {
        name: None
        for name in (
            "region",
            "zone",
            "woreda",
            "kebele",
            "region_id",
            "zone_id",
            "woreda_id",
            "kebele_id",
            "geo_lowest_level_value_id",
            "geo_code_hierarchy_json",
        )
    }
    base.update(kwargs)
    return SimpleNamespace(**base)


@pytest.fixture(autouse=True)
def stand_in(monkeypatch):
    return catalogue(monkeypatch, geography=GEOGRAPHY)


def run(coro):
    return asyncio.run(coro)


def test_lowest_value_alone_fills_all_four_levels():
    row = make_row(geo_lowest_level_value_id="ET04010101")
    assert run(sync.sync_admin_area(row)) is True
    assert (row.region, row.zone, row.woreda, row.kebele) == (
        "Oromia",
        "East Shewa",
        "Adama",
        "Dire Arerti",
    )
    assert (row.region_id, row.zone_id, row.woreda_id, row.kebele_id) == (
        "ET04",
        "ET0401",
        "ET040101",
        "ET04010101",
    )
    assert row.geo_code_hierarchy_json["lowest_level_value_id"] == "ET04010101"


def test_a_woreda_code_leaves_the_kebele_empty():
    row = make_row(geo_lowest_level_value_id="ET040101")
    run(sync.sync_admin_area(row))
    assert (row.woreda, row.kebele, row.kebele_id) == ("Adama", None, None)


def test_names_alone_find_their_ids_each_under_its_parent(monkeypatch):
    # Two woredas are called Adama: the one under the row's zone is taken.
    catalogue(monkeypatch, geography={**GEOGRAPHY, "ET0402": ("zone", "Arsi", "ET04"),
                                      "ET040201": ("woreda", "Adama", "ET0402")})
    row = make_row(region="Oromia", zone="East Shewa", woreda="Adama", kebele="Dire Arerti")
    assert run(sync.sync_admin_area(row)) is True
    assert (row.region_id, row.zone_id, row.woreda_id, row.kebele_id) == ("ET04", "ET0401", "ET040101", "ET04010101")


def test_unknown_code_changes_nothing():
    row = make_row(geo_lowest_level_value_id="ET99999999")
    assert run(sync.sync_admin_area(row)) is False
    assert (row.region, row.zone, row.woreda, row.kebele) == (None, None, None, None)
    assert row.geo_code_hierarchy_json is None


def test_master_data_failure_changes_nothing(stand_in):
    stand_in.down = True
    row = make_row(geo_lowest_level_value_id="ET04010101")
    assert run(sync.sync_admin_area(row)) is False
    assert row.region is None


def test_an_existing_document_is_left_alone():
    document = {
        "hierarchy": [
            {
                "level_mnemonic": "region",
                "level_value_id": "ET04",
                "level_value_mnemonic": "Oromia",
            }
        ]
    }
    row = make_row(
        geo_lowest_level_value_id="ET04010101", geo_code_hierarchy_json=document
    )
    run(sync.sync_admin_area(row))
    assert row.geo_code_hierarchy_json is document
    assert row.zone_id is None
