"""Ask the Farmer Registry for a Farmer this registry does not hold yet.

Turned on by REGISTRY_FARMER_REFERENCE_ASYNC_SEARCH_URL (the Farmer partner API's /dci/async/search). The
request is the signed, consented search the lookup already builds; the Farmer Registry acknowledges it and later
publishes the answer to this registry's topic. The answer is ingested by the platform's pipeline (seed
96a_farmer_from_registry_search.sql), which adds the Farmer for approval. Nothing here waits for the answer.
"""
import logging

import httpx
from sqlalchemy import select

from .configuration import configured_lookup, setting
from .profile import FarmerReferenceError

_logger = logging.getLogger("oan-farmer-reference-request")


def enabled() -> bool:
    return bool((setting("ASYNC_SEARCH_URL") or "").strip())


async def farmer_is_here(session, farmer_id: str) -> bool:
    """True when an active Farmer with this Farmer ID is in this registry's Farmer register."""
    from ..register_domain.models import G2PRegisterFarmer
    found = (await session.execute(select(G2PRegisterFarmer.internal_record_id).where(
        G2PRegisterFarmer.functional_record_id == farmer_id,
        G2PRegisterFarmer.record_status == "ACTIVE").limit(1))).first()
    return found is not None


async def request_farmer(farmer_id: str, fayda_fan_id: str | None = None, fayda_fin: str | None = None) -> bool:
    """Send the asynchronous search; True when the Farmer Registry acknowledged it."""
    try:
        lookup = configured_lookup()
        request = lookup.build_request(farmer_id, fayda_fan_id, fin=fayda_fin)
        async with httpx.AsyncClient(timeout=lookup.config.timeout_seconds, follow_redirects=False) as client:
            response = await client.post(setting("ASYNC_SEARCH_URL").strip(), json=request)
        ack = ((response.json() or {}).get("message") or {})
        if response.status_code == 200 and ack.get("ack_status") == "ACK":
            return True
        _logger.warning("Farmer search was not acknowledged: %s %s", response.status_code, ack.get("error"))
    except (FarmerReferenceError, httpx.HTTPError, ValueError, OSError) as error:
        _logger.warning("Farmer search could not be sent: %s", type(error).__name__)
    return False
