"""A service token for ingestion workers.

ODK and the other ingested channels submit an intake in the Celery worker, where no one is signed in, so the
approval workflow would have no token to start with. The worker signs in as the registry's own staff-portal client
(the one the platform's worker settings already hold) and submits the normal intake policy with that token. Nothing
about the client or its secret is ever put in a message or a log.
"""
import os
from urllib.parse import urlsplit

import httpx
from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException

_PREFIX = "REGISTRY_CELERY_WORKERS_AWE_"
REFUSAL = ("The approval could not be started for this submission. Try again in a few minutes; "
           "if it keeps failing, tell the administrator")


async def service_bearer() -> str:
    try:
        url = os.environ[_PREFIX + "TOKEN_URL"]
        parsed = urlsplit(url)
        if (parsed.username or parsed.password or parsed.query or parsed.fragment or
                not parsed.hostname or parsed.scheme not in {"http", "https"}):
            raise ValueError
        async with httpx.AsyncClient(timeout=8, follow_redirects=False) as client:
            response = await client.post(url, data={
                "grant_type": "client_credentials",
                "client_id": os.environ[_PREFIX + "CLIENT_ID"],
                "client_secret": os.environ[_PREFIX + "CLIENT_SECRET"]})
            response.raise_for_status()
            token = response.json()["access_token"]
        if not isinstance(token, str) or not token.strip():
            raise ValueError
        return token
    except (TypeError, KeyError, ValueError, httpx.HTTPError):
        raise G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1], message=REFUSAL) from None
