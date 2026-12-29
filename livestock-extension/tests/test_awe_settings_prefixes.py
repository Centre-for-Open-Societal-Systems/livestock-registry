"""The platform resolves shared AWE fields from the active process settings."""
import importlib
import sys

import pytest

pytest.importorskip("openg2p_registry_core")

sys.modules.setdefault(
    "openg2p_registry_extensions",
    importlib.import_module("openg2p_registry_livestock_extension"),
)

from openg2p_fastapi_common.context import config_registry  # noqa: E402
from openg2p_registry_celery_worker.config import Settings as WorkerSettings  # noqa: E402
from openg2p_registry_core.helpers.awe_config import get_awe_settings  # noqa: E402
from openg2p_registry_partner_api.config import Settings as PartnerSettings  # noqa: E402
from openg2p_registry_staff_api.config import Settings as StaffSettings  # noqa: E402


PROCESSES = [
    ("partner", PartnerSettings, "REGISTRY_PARTNER_API_AWE_"),
    ("worker", WorkerSettings, "REGISTRY_CELERY_WORKERS_AWE_"),
]
FIELDS = {
    "ENABLED": "true",
    "BASE_URL": "http://process-awe.example.test",
    "DEFAULT_CALLBACK_URL": "http://process-callback.example.test/awe/webhooks/decision",
    "CALLBACK_SECRET_ID": "process-registry",
    "CALLBACK_HMAC_SECRET": "unused-test-secret",
    "HTTP_TIMEOUT_SECONDS": "17",
    "WEBHOOK_TIMESTAMP_TOLERANCE_SECONDS": "91",
}


def clear_awe_environment(monkeypatch):
    for prefix in ("REGISTRY_CORE_AWE_", "REGISTRY_PARTNER_API_AWE_", "REGISTRY_CELERY_WORKERS_AWE_"):
        for suffix in FIELDS:
            monkeypatch.delenv(prefix + suffix, raising=False)


def install_process_config(monkeypatch, settings_type):
    previous = config_registry.get()
    config_registry.set([])
    # The deployment images for partner-api and celery-worker do not contain the
    # staff-api package. The test image is based on staff-api, so hide that module
    # to exercise the same fallback used by those two runtime processes.
    monkeypatch.setitem(sys.modules, "openg2p_registry_staff_api", None)
    monkeypatch.setitem(sys.modules, "openg2p_registry_staff_api.config", None)
    settings_type.get_config()  # same first config creation performed by each main module
    return previous


@pytest.mark.parametrize("name,settings_type,prefix", PROCESSES)
def test_awe_fields_are_read_from_the_process_prefix(monkeypatch, name, settings_type, prefix):
    clear_awe_environment(monkeypatch)
    for suffix, value in FIELDS.items():
        monkeypatch.setenv(prefix + suffix, value)
        monkeypatch.setenv("REGISTRY_CORE_AWE_" + suffix, "core-value")
    previous = install_process_config(monkeypatch, settings_type)
    try:
        settings = get_awe_settings()
        assert settings.awe_enabled is True, name
        assert settings.awe_base_url == FIELDS["BASE_URL"]
        assert settings.awe_default_callback_url == FIELDS["DEFAULT_CALLBACK_URL"]
        assert settings.awe_callback_secret_id == FIELDS["CALLBACK_SECRET_ID"]
        assert settings.awe_callback_hmac_secret == FIELDS["CALLBACK_HMAC_SECRET"]
        assert settings.awe_http_timeout_seconds == 17
        assert settings.awe_webhook_timestamp_tolerance_seconds == 91
    finally:
        config_registry.set(previous)


@pytest.mark.parametrize("name,settings_type,_prefix", PROCESSES)
def test_core_prefix_does_not_configure_a_process_scoped_awe_settings(monkeypatch, name, settings_type, _prefix):
    clear_awe_environment(monkeypatch)
    for suffix in FIELDS:
        monkeypatch.setenv("REGISTRY_CORE_AWE_" + suffix, "core-value")
    previous = install_process_config(monkeypatch, settings_type)
    try:
        settings = get_awe_settings()
        assert settings.awe_enabled is False, name
        assert settings.awe_base_url == "http://localhost:8000", name
        assert settings.awe_http_timeout_seconds == 30.0, name
        assert settings.awe_default_callback_url is None
        assert settings.awe_callback_secret_id is None
        assert settings.awe_callback_hmac_secret is None
        assert settings.awe_webhook_timestamp_tolerance_seconds == 300, name
    finally:
        config_registry.set(previous)


@pytest.mark.parametrize("name,settings_type,prefix", PROCESSES)
def test_other_process_settings_ignore_core_prefix_values(monkeypatch, name, settings_type, prefix):
    clear_awe_environment(monkeypatch)
    monkeypatch.setenv(prefix.replace("AWE_", "") + "VALIDATE_ATTRIBUTE_VALUES", "true")
    monkeypatch.setenv("REGISTRY_CORE_VALIDATE_ATTRIBUTE_VALUES", "false")
    settings = settings_type()
    assert settings.validate_attribute_values is True, name


def test_staff_process_uses_its_prefix_for_registrant_auth(monkeypatch):
    prefix = "REGISTRY_STAFF_PORTAL_API_"
    monkeypatch.delenv("REGISTRY_CORE_REGISTRANT_AUTH_REDIS_URL", raising=False)
    monkeypatch.delenv("REGISTRY_CORE_REGISTRANT_AUTH_SESSION_STORE_BACKEND", raising=False)
    monkeypatch.setenv("REGISTRY_CORE_REGISTRANT_AUTH_REDIS_URL", "redis://core-redis:6379/1")
    monkeypatch.setenv("REGISTRY_CORE_REGISTRANT_AUTH_SESSION_STORE_BACKEND", "memory")
    monkeypatch.setenv(prefix + "REGISTRANT_AUTH_REDIS_URL", "redis://staff-redis:6379/0")
    monkeypatch.setenv(prefix + "REGISTRANT_AUTH_SESSION_STORE_BACKEND", "redis")
    monkeypatch.setenv("REGISTRY_CORE_VALIDATE_ATTRIBUTE_VALUES", "false")
    monkeypatch.setenv(prefix + "VALIDATE_ATTRIBUTE_VALUES", "true")
    previous = config_registry.get()
    config_registry.set([])
    try:
        process_settings = StaffSettings.get_config()
        assert process_settings.registrant_auth_redis_url == "redis://staff-redis:6379/0"
        assert process_settings.registrant_auth_session_store_backend == "redis"
        assert process_settings.validate_attribute_values is True
    finally:
        config_registry.set(previous)
