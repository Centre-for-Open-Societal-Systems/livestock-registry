"""The livestock code lists and geography, read through the platform's Master Data client.

The platform caches by published version and keeps serving the last good data when Master Data is down
(openg2p_registry_core.helpers.master_data_client). This module adds what the livestock rules need on top: a
value's label and parent without knowing its list, the attributes of a value, and a place's chain by id or name.

Every lookup degrades the same way: a Master Data that is not configured or not reachable yields "unknown"
(``None`` / the raw code), never an exception out of a validation.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from openg2p_registry_core.helpers.master_data_client import get_master_data_client

_logger = logging.getLogger("livestock-master-data")


async def get_list(list_code: str) -> dict[str, dict[str, Any]] | None:
    """The active values of one Master Data list, keyed by value code, each with its ``attributes`` (what a
    country pack declares in the list's ``attribute_schema``, e.g. a species' ``requires_ear_tag``).
    None when Master Data does not know the list or cannot be read."""
    try:
        return (await get_master_data_client().list_values(list_code)).by_code
    except Exception as exc:
        _logger.warning("Master Data list %s unavailable: %s", list_code, exc)
        return None


async def get_value(value_code: str | None) -> Optional[dict[str, Any]]:
    """One value of any list: the codes the livestock records hold are unique across lists."""
    if not value_code:
        return None
    try:
        summaries = await get_master_data_client().get_lists()
    except Exception as exc:
        _logger.warning("Master Data lists unavailable: %s", exc)
        return None
    for summary in summaries:
        if summary.get("current_version_no") is None:
            continue
        value = (await get_list(summary.get("list_id")) or {}).get(str(value_code).strip())
        if value:
            return value
    return None


async def display(value_code: str | None) -> str:
    """The label of a value code, or the code itself when it is not a known value."""
    return str((await get_value(value_code) or {}).get("display") or value_code)


async def parent(value_code: str | None) -> Optional[str]:
    """The parent code of a value (a breed's species), None when unknown or none."""
    return (await get_value(value_code) or {}).get("parent_code") or None


async def value_attributes(list_code: str, value_code: str | None) -> dict[str, Any]:
    """``attributes`` of one value of a list; empty when the value or the list is unknown."""
    if not value_code:
        return {}
    values = await get_list(list_code) or {}
    return dict((values.get(str(value_code).strip()) or {}).get("attributes") or {})


async def geo_chain(level_value_id: str | None) -> list[dict[str, Any]]:
    """The geo unit and its parents, most general first, as hierarchy entries (``level_mnemonic``,
    ``level_value_id``, ``level_value_mnemonic``); [] when Master Data does not have it in use."""
    if not level_value_id or not str(level_value_id).strip():
        return []
    try:
        chain = await get_master_data_client().geo_unit(str(level_value_id).strip())
    except Exception as exc:
        _logger.warning("Master Data geography unavailable: %s", exc)
        return []
    if chain is None or not chain.active:
        return []
    return [{"level_mnemonic": unit.level_mnemonic, "level_value_id": unit.unit_id,
             "level_value_mnemonic": unit.name} for unit in chain.units]


async def geo_label(level_value_id: str | None) -> Optional[str]:
    """The display name of a geo unit id (``10101888001`` -> ``Badme``), None when Master Data does not know it."""
    chain = await geo_chain(level_value_id)
    return (chain[-1]["level_value_mnemonic"] or None) if chain else None


async def geo_id_for(level: str, name: str | None, parent_id: str | None = None) -> Optional[str]:
    """The id of the geo unit called ``name`` at ``level`` (region / zone / woreda / kebele), under the parent
    when one is known; None unless exactly one unit matches."""
    if not name or not str(name).strip():
        return None
    try:
        client = get_master_data_client()
        levels = (await client.geo_levels())[1]
        level_id = next(row["level_id"] for row in levels if (row.get("level_mnemonic") or "").casefold() == level)
        units = await client.geo_units(level=level_id, parent_unit_id=parent_id)
    except Exception as exc:
        _logger.warning("Master Data geography unavailable: %s", exc)
        return None
    want = str(name).strip().casefold()
    matches = [unit["unit_id"] for unit in units if (unit.get("name") or "").strip().casefold() == want]
    return matches[0] if len(matches) == 1 else None
