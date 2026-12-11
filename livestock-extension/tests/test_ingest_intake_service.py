"""What the Celery worker needs to submit an ODK intake: the API's intake service and a service token."""
import asyncio
from unittest import mock

import httpx
import pytest

pytest.importorskip("openg2p_registry_core")  # the platform packages are in the native image checks
from openg2p_fastapi_common.context import component_registry
from openg2p_registry_core.errors import G2PRegistryException
from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService

from openg2p_registry_livestock_extension import service_bearer as sb
from openg2p_registry_livestock_extension.farmer_reference.validate import FarmerLinkIntakeService

ENV = {
    "REGISTRY_CELERY_WORKERS_AWE_TOKEN_URL": "https://keycloak.example/realms/staff/protocol/openid-connect/token",
    "REGISTRY_CELERY_WORKERS_AWE_CLIENT_ID": "livestock-registry-staff-portal",
    "REGISTRY_CELERY_WORKERS_AWE_CLIENT_SECRET": "s3cret-value",
}


def _client(handler):
    real = httpx.AsyncClient
    return lambda **kwargs: real(transport=httpx.MockTransport(handler), **kwargs)


def _run(env=ENV, handler=None):
    handler = handler or (lambda request: httpx.Response(200, json={"access_token": "tok"}))
    with mock.patch.dict("os.environ", env, clear=True), mock.patch.object(sb.httpx, "AsyncClient", _client(handler)):
        return asyncio.run(sb.service_bearer())


def test_the_worker_signs_in_with_its_own_client_and_returns_the_token():
    seen = {}

    def handler(request):
        seen["body"] = request.content.decode()
        return httpx.Response(200, json={"access_token": "tok"})

    assert _run(handler=handler) == "tok"
    assert "grant_type=client_credentials" in seen["body"]
    assert "client_id=livestock-registry-staff-portal" in seen["body"]


@pytest.mark.parametrize("env", [
    {k: v for k, v in ENV.items() if k != "REGISTRY_CELERY_WORKERS_AWE_CLIENT_SECRET"},
    {**ENV, "REGISTRY_CELERY_WORKERS_AWE_TOKEN_URL": "https://user:pw@keycloak.example/token"},
    {**ENV, "REGISTRY_CELERY_WORKERS_AWE_TOKEN_URL": "ftp://keycloak.example/token"},
])
def test_a_missing_secret_or_an_unsafe_url_is_refused_without_a_request(env):
    def handler(request):
        raise AssertionError("no request may be made")

    with pytest.raises(G2PRegistryException) as refused:
        _run(env, handler)
    assert "s3cret" not in str(refused.value) and "pw" not in str(refused.value)


@pytest.mark.parametrize("response", [httpx.Response(401), httpx.Response(200, json={}),
                                      httpx.Response(200, json={"access_token": " "})])
def test_a_failed_sign_in_is_refused_in_plain_words_that_hold_no_secret(response):
    with pytest.raises(G2PRegistryException) as refused:
        _run(handler=lambda request: response)
    assert sb.REFUSAL in str(refused.value)
    assert "s3cret" not in str(refused.value)


def test_loading_the_worker_module_puts_the_farmer_link_service_ahead_of_the_platform_one():
    from openg2p_registry_livestock_extension import intake_worker  # noqa: F401

    services = [item for item in component_registry if isinstance(item, G2PIntakeFormDataService)]
    assert isinstance(services[0], FarmerLinkIntakeService)
