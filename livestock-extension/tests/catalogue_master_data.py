"""Master Data for a test: the platform's own stand-in for the catalogue API, behind the platform's client."""

from openg2p_registry_core.helpers import master_data_client
from openg2p_registry_core.testing.master_data_stub import CatalogueStub


def master_data(monkeypatch, lists=None, geography=None):
    """A stand-in holding ``lists`` ({list_code: {value_code: display}}) and ``geography``
    ({unit_id: (level, name, parent_unit_id)}), installed as the process's Master Data client."""
    stub = CatalogueStub()
    for code, values in (lists or {}).items():
        stub.publish_list(code, [{"value_code": value, "display": label} for value, label in values.items()])
    if geography:
        stub.publish_geography(
            [{"level_id": level, "level_mnemonic": level} for level in {row[0] for row in geography.values()}],
            [{"unit_id": unit, "level_id": level, "name": name, "parent_unit_id": parent}
             for unit, (level, name, parent) in geography.items()])
    monkeypatch.setattr(master_data_client, "_client", stub.client())
    return stub
