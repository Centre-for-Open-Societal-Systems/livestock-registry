"""master_data_lists over the platform's own Master Data client, against its in-memory catalogue."""

import asyncio
import os

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.helpers import set_master_data_client
from openg2p_registry_core.testing.master_data_stub import CatalogueStub

from openg2p_registry_livestock_extension import master_data_lists as lists

pytestmark = pytest.mark.skipif(
    "livestock" not in os.environ.get("REGISTRY_EXTENSION_MODULE", "livestock"), reason="livestock code lists")


@pytest.fixture
def catalogue(monkeypatch):
    stub = CatalogueStub()
    stub.publish_list("LIVESTOCK_SPECIES", [
        {"value_code": "GOATS", "display": "Goats", "sort_order": 2},
        {"value_code": "CATTLE", "display": "Cattle", "sort_order": 1, "attributes": {"requires_ear_tag": True}},
    ])
    stub.publish_list("LIVESTOCK_BREED", [{"value_code": "BORAN", "display": "Boran", "parent_code": "CATTLE"}])
    stub.publish_geography(
        [{"level_id": "L1", "level_mnemonic": "region"}, {"level_id": "L2", "level_mnemonic": "zone"}],
        [{"unit_id": "ET04", "level_id": "L1", "name": "Oromia"},
         {"unit_id": "ET0404", "level_id": "L2", "name": "East Shewa", "parent_unit_id": "ET04"}])
    # poll_seconds=0: a new version is seen at the next read.
    previous = set_master_data_client(stub.client(poll_seconds=0))
    for name, empty in (("_values_by_id", {}), ("_values_by_attribute", {}), ("_values_expire_at", 0.0),
                        ("_geo_index", None), ("_geo_label_cache", {})):
        monkeypatch.setattr(lists, name, empty)
    yield stub
    set_master_data_client(previous)


def test_values_labels_and_parents_come_from_the_catalogue(catalogue):
    async def read():
        return ([value["value_id"] for value in await lists.get_values("LIVESTOCK_SPECIES")],
                await lists.display("BORAN"), await lists.parent("BORAN"),
                await lists.value_attributes("LIVESTOCK_SPECIES", "CATTLE"))

    assert asyncio.run(read()) == (["CATTLE", "GOATS"], "Boran", "CATTLE", {"requires_ear_tag": True})


def test_an_unknown_list_is_empty_and_master_data_is_not_taken_for_down(catalogue, caplog):
    async def read():
        return await lists.get_list("NO_SUCH_LIST"), await lists.get_values("NO_SUCH_LIST")

    assert asyncio.run(read()) == ({}, [])
    assert not caplog.records


def test_master_data_down_gives_unknown_not_an_error(catalogue):
    catalogue.down = True

    async def read():
        return (await lists.get_list("LIVESTOCK_SPECIES"), await lists.get_values("LIVESTOCK_SPECIES"),
                await lists.display("CATTLE"), await lists.geo_label("ET04"), await lists.geo_chain("ET0404"))

    assert asyncio.run(read()) == (None, [], "CATTLE", None, [])


def test_geo_read_failures_log_the_id_and_exception_type(monkeypatch, caplog):
    class Broken:
        async def geo_unit(self, unit_id):
            raise TimeoutError()

    monkeypatch.setattr(lists, "_client", Broken)
    monkeypatch.setattr(lists, "_geo_label_cache", {})
    assert asyncio.run(lists.geo_label("ET04")) is None
    assert asyncio.run(lists.geo_chain("ET04")) == []
    assert caplog.text.count("ET04") == 2
    assert caplog.text.count("TimeoutError") == 2


def test_the_geography_is_read_once_per_version(catalogue):
    async def chain():
        return [(unit["level_mnemonic"], unit["level_value_id"], unit["level_value_mnemonic"])
                for unit in await lists.geo_chain("ET0404")]

    async def read():
        first = await chain(), await lists.geo_id_for("zone", "east shewa", parent_id="ET04")
        reads = catalogue.calls["/catalogue/get_geo_units"]
        catalogue.publish_geography([{"level_id": "L2", "level_mnemonic": "zone"}],
                                    [{"unit_id": "ET0404", "level_id": "L2", "name": "Shewa"}])
        return first, reads, await chain()

    first, reads, renamed = asyncio.run(read())
    assert first == ([("region", "ET04", "Oromia"), ("zone", "ET0404", "East Shewa")], "ET0404")
    assert reads == 1
    assert renamed == [("zone", "ET0404", "Shewa")]
