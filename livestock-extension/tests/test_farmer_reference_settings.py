"""Farmer lookup settings are read from REGISTRY_FARMER_REFERENCE_* only."""
import importlib
import json
import os
from unittest import mock

import pytest

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
configuration = importlib.import_module(PACKAGE + ".farmer_reference.configuration")
profile = importlib.import_module(PACKAGE + ".farmer_reference.profile")
P = "REGISTRY_FARMER_REFERENCE_"


def test_the_setting_is_read_with_its_default():
    with mock.patch.dict(os.environ, {P + "SOURCE_ID": "src"}, clear=True):
        assert configuration.setting("SOURCE_ID") == "src"
        assert configuration.setting("SIGNING_ALGORITHM", "RS256") == "RS256"
        assert configuration.setting("MISSING") is None


def test_the_old_prefix_is_no_longer_read():
    with mock.patch.dict(os.environ, {"COSS_FARMER_SOURCE_ID": "old"}, clear=True):
        assert configuration.setting("SOURCE_ID") is None


def _env(tmp_path, contract):
    (tmp_path / "contract.json").write_text(json.dumps(contract))  # a stale file is never read
    (tmp_path / "private.pem").write_text("private")
    (tmp_path / "public.pem").write_text("public")
    values = {"DCI_URL": "https://farmer.invalid/dci/registry/sync/search", "SENDER_ID": "livestock",
              "SOURCE_ID": "farmer", "SIGNING_KID": "k1", "SOURCE_KID": "k2", "CONSENT_AUDIENCE": "a",
              "CONSENT_CONTROLLER": "c", "CONSENT_PURPOSE": "p", "CONSENT_SCOPES": "one, two",
              "SIGNING_KEY_FILE": str(tmp_path / "private.pem"), "SOURCE_PUBLIC_KEY_FILE": str(tmp_path / "public.pem")}
    return {P + name: value for name, value in values.items()}


def test_a_complete_configuration_builds_the_lookup(tmp_path):
    with mock.patch.dict(os.environ, _env(tmp_path, {"farmer_id": "farmer.functional_id"}), clear=True):
        client = configuration.configured_lookup()
    assert client.config.consent_scopes == ("one", "two")
    assert client.contract.farmer_id == "farmer_reference.farmer_id"
    assert client.contract.status == "farmer_reference.record_status"


@pytest.mark.parametrize("missing", ["DCI_URL", "SIGNING_KEY_FILE", "CONSENT_SCOPES"])
def test_a_missing_setting_refuses_the_lookup(tmp_path, missing):
    env = _env(tmp_path, {})
    del env[P + missing]
    with mock.patch.dict(os.environ, env, clear=True):
        with pytest.raises(profile.FarmerReferenceError, match="LOOKUP_CONFIGURATION_REQUIRED"):
            configuration.configured_lookup()


@pytest.mark.parametrize("contract", [{"photo": "x"}, {"profile_paths": {}}, {"farmer_id": ""}, {"status": "a..b"}, []])
def test_an_earlier_contract_file_cannot_change_the_mapping(tmp_path, contract):
    with mock.patch.dict(os.environ, _env(tmp_path, contract), clear=True):
        client = configuration.configured_lookup()
    assert client.contract == configuration.RecordContract()
