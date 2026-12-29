"""What the platform fills of the region to kebele chain by itself, and what it leaves to the extension.

G2PGeo writes geo_code_hierarchy_json from Master Data when geo_lowest_level_value_id is set. A record from the
ODK template carries its own chain, so its per-level columns fill without the extension reading Master Data for
it. A save that sends the chosen place with an empty document overwrites what the platform just wrote: that row
keeps the extension's fallback (admin_area_sync).
"""

import asyncio
import importlib
import json
import os
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.cache import init_cache
from openg2p_registry_core.helpers import set_master_data_client
from openg2p_registry_core.testing.master_data_stub import CatalogueStub
from openg2p_registry_core.services import G2PGeoHierarchyService
from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
pytestmark = pytest.mark.skipif("livestock" not in PACKAGE, reason="livestock location columns")

EXTENSION = Path(__file__).resolve().parents[1] / "src/openg2p_registry_livestock_extension"
REPO = EXTENSION.parents[2]
lists = importlib.import_module(f"{PACKAGE}.master_data_lists")
sync = importlib.import_module(f"{PACKAGE}.register_domain.services.admin_area_sync")
models = importlib.import_module(f"{PACKAGE}.register_domain.models")

PLACES = [("region", "ET04", "Oromia"), ("zone", "ET0404", "East Shewa"),
          ("woreda", "ET040404", "Adama"), ("kebele", "ET04040404", "Dire Arerti")]
KEBELE = PLACES[-1][1]


@pytest.fixture(autouse=True)
def master_data(monkeypatch):
    catalogue = CatalogueStub()
    catalogue.publish_geography(
        [{"level_id": level, "level_mnemonic": level} for level, _, _ in PLACES],
        [{"unit_id": value_id, "level_id": level, "name": name, "parent_unit_id": PLACES[at - 1][1] if at else None}
         for at, (level, value_id, name) in enumerate(PLACES)])
    init_cache()  # as every service does at start-up; the platform caches the hierarchy
    previous = set_master_data_client(catalogue.client())
    service = object.__new__(G2PGeoHierarchyService)
    monkeypatch.setattr(G2PGeoHierarchyService, "get_component", lambda: service)
    lists._geo_label_cache.clear()
    yield
    lists._geo_label_cache.clear()
    set_master_data_client(previous)


def intake_row(payload):
    """The livestock intake row core builds from a section record."""
    schemas = importlib.import_module(f"{PACKAGE}.register_domain.schemas")
    schema_data = schemas.G2PIntakeFormSchemaLivestock(**payload).model_dump()
    service = object.__new__(G2PIntakeFormDataService)
    return models.G2PIntakeFormLivestock(
        **service._build_record_data(schema_data, payload, models.G2PIntakeFormLivestock))


def chain(row):
    return [(level, getattr(row, f"{level}_id"), getattr(row, level)) for level, _, _ in PLACES]


def odk_location():
    """The location record the ODK template makes of a submission that picked a kebele."""
    submissions = json.loads((REPO / "odk/sample_submissions.json").read_text(encoding="utf-8"))["value"]
    submission = submissions[0]
    submission.setdefault("location", {}).update({f"{level}_code": value_id for level, value_id, _ in PLACES})
    template = Environment().from_string(
        (EXTENSION / "templates/odk_to_livestock_intake.j2").read_text(encoding="utf-8"))
    (record,) = json.loads(template.render(expanded=submission))["ls_livestock_location"]
    return record


def test_an_odk_record_gets_the_whole_chain_without_the_fallback(monkeypatch):
    async def no_fallback(row):
        return False

    monkeypatch.setattr(sync, "_hierarchy_from_lowest_value", no_fallback)
    record = odk_location()
    assert record["geo_lowest_level_value_id"] == KEBELE
    row = intake_row(record)
    asyncio.run(sync.sync_admin_area(row))
    assert chain(row) == PLACES


def test_the_platform_writes_the_chain_of_a_record_that_sends_only_the_chosen_place():
    row = intake_row({"geo_lowest_level_value_id": KEBELE})
    assert [e["level_value_id"] for e in row.geo_code_hierarchy_json["hierarchy"]] == [p[1] for p in PLACES]


def test_an_empty_document_in_the_record_overwrites_the_platforms_chain_so_the_fallback_stays():
    row = intake_row({"geo_lowest_level_value_id": KEBELE, "geo_code_hierarchy_json": None})
    assert row.geo_code_hierarchy_json is None
    asyncio.run(sync.sync_admin_area(row))
    assert chain(row) == PLACES


def test_section_save_reads_only_the_chosen_place_from_a_large_geography(monkeypatch):
    catalogue = CatalogueStub()
    levels = [{"level_id": str(i), "level_mnemonic": level} for i, (level, _, _) in enumerate(PLACES)]
    units = [{"unit_id": value_id, "level_id": str(i), "name": name,
              "parent_unit_id": PLACES[i - 1][1] if i else None}
             for i, (_, value_id, name) in enumerate(PLACES)]
    units += [{"unit_id": f"X{i}", "level_id": "0", "name": f"Place {i}"}
              for i in range(22718 - len(units) - 1)]
    units.append({"unit_id": "RETIRED", "level_id": "0", "name": "Retired", "status": "RETIRED"})
    catalogue.publish_geography(levels, units)
    respond = catalogue._handle

    def delayed(request):
        time.sleep(0.05)
        return respond(request)

    catalogue._handle = delayed
    previous = set_master_data_client(catalogue.client(poll_seconds=0))
    try:
        init_cache()
        for unit_id, expected in ((KEBELE, PLACES), ("MISSING", None), ("RETIRED", None)):
            lists._geo_label_cache.clear()
            row = SimpleNamespace(geo_lowest_level_value_id=unit_id, geo_code_hierarchy_json=None,
                                  **{f"{level}{suffix}": None for level, _, _ in PLACES
                                     for suffix in ("", "_id")})
            asyncio.run(sync.sync_admin_area(row))
            assert bool(row.geo_code_hierarchy_json) is (expected is not None)
            assert catalogue.calls["/catalogue/get_geo_units"] == 0
            assert catalogue.calls["/catalogue/get_geo_unit"] == 1
            catalogue.calls.clear()
    finally:
        set_master_data_client(previous)
