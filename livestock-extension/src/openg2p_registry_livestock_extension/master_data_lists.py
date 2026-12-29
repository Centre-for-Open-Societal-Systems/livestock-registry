"""The livestock code lists and geography, read from Master Data.

The registry keeps no copy of a country's code lists: species, breed, vaccine,
disease and the like live in the Master Data service. They are read through the
platform's client of Master Data's catalogue API
(openg2p_registry_core.helpers.get_master_data_client, settings
``registry_<app>_master_data_api_url`` / ``_token_url`` / ``_client_id`` /
``_client_secret``), which caches every published version and keeps serving the
last good one while Master Data is down. The livestock rules also need a value's
label (for a message a user can act on), its parent (a breed's or vaccine's
species) and the values of one list (ODK normalisation), so this module indexes
the values of every list and serves those from its own short cache.

Every lookup degrades the way the old table lookups did: a Master Data that is
not configured or not reachable yields "unknown" (``None`` / the raw id), never
an exception out of a validation. A list Master Data does not have is an empty
list, not a Master Data that is down.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Optional

_logger = logging.getLogger("livestock-master-data")

_CACHE_SECONDS = 300.0

_values_by_id: dict[str, dict[str, Any]] = {}
_values_by_attribute: dict[str, list[dict[str, Any]]] = {}
_values_expire_at = 0.0

# One index of the geography per process: (platform client, geography version, index).
_geo_index: Optional[tuple[Any, int, dict[str, dict[str, Any]]]] = None


def _platform_client():
    from openg2p_registry_core.helpers import get_master_data_client

    return get_master_data_client()


class MasterDataReads:
    """The reads this module needs, over the platform's Master Data client."""

    async def list_values(self, list_code: str) -> list[dict[str, Any]]:
        """The active values of one list; [] when Master Data has no such list."""
        from openg2p_registry_core.helpers import MasterDataNotFound

        try:
            snapshot = await _platform_client().list_values(list_code)
        except MasterDataNotFound:
            return []
        return [value for value in snapshot.values if value.get("value_id")]

    async def list_ids(self) -> list[str]:
        return [item["list_id"] for item in await _platform_client().get_lists() if item.get("list_id")]

    async def _load_geo_index(self) -> dict[str, dict[str, Any]]:
        """{unit id: its unit}, read once per published version of the geography."""
        global _geo_index
        client = _platform_client()
        version = await client.geo_version()
        if _geo_index is None or _geo_index[0] is not client or _geo_index[1] != version:
            _, levels = await client.geo_levels(version=version)
            mnemonics = {level["level_id"]: level.get("level_mnemonic") or "" for level in levels}
            units = await client.geo_units(version=version)
            _geo_index = (client, version, {
                unit["unit_id"]: {
                    "level_value_id": unit["unit_id"],
                    "level_mnemonic": mnemonics.get(unit.get("level_id"), ""),
                    "level_value_mnemonic": unit.get("name") or "",
                    "parent_level_value_id": unit.get("parent_unit_id") or None,
                }
                for unit in units
            })
        return _geo_index[2]


def _client():
    return MasterDataReads()


async def _load_values() -> None:
    """Index the values of every list; served from the cache until it expires."""
    global _values_by_id, _values_by_attribute, _values_expire_at
    now = time.monotonic()
    if now < _values_expire_at:
        return

    client = _client()
    by_id: dict[str, dict[str, Any]] = {}
    by_attribute: dict[str, list[dict[str, Any]]] = {}
    for list_id in await client.list_ids():
        for row in await client.list_values(list_id):
            entry = {
                "value_id": row["value_id"],
                "attribute_id": list_id,
                "value_code": row.get("value_code"),
                "value_display": row.get("display"),
                "parent_value_id": row.get("parent_code") or None,
                "sort_order": row.get("sort_order"),
            }
            by_id[entry["value_id"]] = entry
            by_attribute.setdefault(list_id, []).append(entry)

    for rows in by_attribute.values():
        rows.sort(key=lambda r: (r.get("sort_order") is None, r.get("sort_order") or 0, r["value_id"]))

    _values_by_id = by_id
    _values_by_attribute = by_attribute
    _values_expire_at = now + _CACHE_SECONDS


async def get_value(value_id: str | None) -> Optional[dict[str, Any]]:
    if not value_id:
        return None
    try:
        await _load_values()
    except Exception as exc:
        _logger.warning("Master Data attribute values unavailable: %s", exc)
        return _values_by_id.get(str(value_id).strip())
    return _values_by_id.get(str(value_id).strip())


async def get_values(attribute_id: str) -> list[dict[str, Any]]:
    """All values of one list, in display order (empty when unknown)."""
    try:
        await _load_values()
    except Exception as exc:
        _logger.warning("Master Data attribute values unavailable: %s", exc)
    return list(_values_by_attribute.get(attribute_id, []))


async def display(value_id: str | None) -> str:
    """The label of a value id, or the id itself when it is not a known value."""
    entry = await get_value(value_id)
    if entry and entry.get("value_display"):
        return str(entry["value_display"])
    return str(value_id)


async def parent(value_id: str | None) -> Optional[str]:
    """parent_value_id of a value (a breed's species), None when unknown or none."""
    entry = await get_value(value_id)
    return (entry or {}).get("parent_value_id") or None


async def get_list(list_code: str) -> dict[str, dict[str, Any]] | None:
    """The ACTIVE values of the published version of one Master Data list,
    keyed by value_id, each with its ``attributes`` (the typed per-value data
    a country pack declares in the list's ``attribute_schema``, e.g. a
    species' ``requires_ear_tag``). Empty when Master Data has no such list,
    None when Master Data is not configured or not reachable."""
    try:
        rows = await _client().list_values(list_code)
    except Exception as exc:
        _logger.warning("Master Data list %s unavailable: %s", list_code, exc)
        return None
    return {
        row["value_id"]: {
            "value_id": row["value_id"],
            "value_code": row.get("value_code"),
            "display": row.get("display"),
            "parent_code": row.get("parent_code") or None,
            "attributes": row.get("attributes") or {},
        }
        for row in rows
    }


async def value_attributes(list_code: str, value_id: str | None) -> dict[str, Any]:
    """``attributes`` of one value of a Master Data list; empty when the value
    or the list is unknown."""
    if not value_id:
        return {}
    values = await get_list(list_code) or {}
    return dict((values.get(str(value_id).strip()) or {}).get("attributes") or {})


_geo_label_cache: dict[str, str] = {}


async def geo_label(level_value_id: str | None) -> Optional[str]:
    """The display name of a geo unit id (``10101888001`` -> ``Badme``),
    None when Master Data does not know it."""
    if not level_value_id:
        return None
    key = str(level_value_id).strip()
    if key in _geo_label_cache:
        return _geo_label_cache[key]
    try:
        client = _client()
        index = await client._load_geo_index()
    except Exception as exc:
        _logger.warning("Master Data geo index unavailable: %s", exc)
        return None
    node = index.get(key) if index else None
    label = (node or {}).get("level_value_mnemonic") or None
    if label:
        _geo_label_cache[key] = label
    return label


async def geo_chain(level_value_id: str | None) -> list[dict[str, Any]]:
    """The geo unit and its parents, most general first, as hierarchy entries
    (``level_mnemonic``, ``level_value_id``, ``level_value_mnemonic``); [] when
    Master Data does not know the id. A parent is followed by id or, for a
    Master Data whose values point at their parent by name, by that name, at
    the level just above the child (a zone and a woreda may share a name)."""
    if not level_value_id or not str(level_value_id).strip():
        return []
    try:
        index = await _client()._load_geo_index()
    except Exception as exc:
        _logger.warning("Master Data geo index unavailable: %s", exc)
        return []
    index = index or {}
    chain: list[dict[str, Any]] = []
    current = str(level_value_id).strip()
    # The cycle guard holds unit ids: a zone and a woreda may share a name.
    seen: set[str] = set()
    while current:
        node = index.get(current)
        if node is None and chain:
            parent_level = _parent_level(chain[-1].get("level_mnemonic"))
            named = [n for n in index.values() if n.get("level_value_mnemonic") == current
                     and (n.get("level_mnemonic") or "").casefold() == parent_level]
            node = named[0] if parent_level and len(named) == 1 else None
        if node is None:
            break
        node_id = str(node.get("level_value_id") or current)
        if node_id in seen:
            break
        seen.add(node_id)
        chain.append({
            "level_mnemonic": node.get("level_mnemonic"),
            "level_value_id": node.get("level_value_id"),
            "level_value_mnemonic": node.get("level_value_mnemonic"),
        })
        current = node.get("parent_level_value_id")
    chain.reverse()
    return chain


GEO_LEVELS = ("region", "zone", "woreda", "kebele")


def _parent_level(level: str | None) -> str | None:
    """The level above ``level`` (zone -> region); None at the top or for a level outside the four."""
    level = (level or "").casefold()
    if level not in GEO_LEVELS or level == GEO_LEVELS[0]:
        return None
    return GEO_LEVELS[GEO_LEVELS.index(level) - 1]


async def geo_id_for(level: str, name: str | None, parent_id: str | None = None,
                     parent_name: str | None = None) -> Optional[str]:
    """The geo value id of ``name`` at ``level`` (region / zone / woreda /
    kebele), under the given parent when one is known; None unless exactly one
    value matches. A parent is matched by id or, for a Master Data whose
    values point at their parent by name, by that name."""
    if not name or not str(name).strip():
        return None
    try:
        index = await _client()._load_geo_index()
    except Exception as exc:
        _logger.warning("Master Data geo index unavailable: %s", exc)
        return None
    want = str(name).strip().casefold()
    matches = [
        vid for vid, node in (index or {}).items()
        if (node.get("level_mnemonic") or "").casefold() == level
        and (node.get("level_value_mnemonic") or "").strip().casefold() == want
    ]
    if len(matches) > 1 and (parent_id or parent_name):
        parents = {p for p in (parent_id, parent_name) if p}
        matches = [vid for vid in matches if index[vid].get("parent_level_value_id") in parents]
    return matches[0] if len(matches) == 1 else None
