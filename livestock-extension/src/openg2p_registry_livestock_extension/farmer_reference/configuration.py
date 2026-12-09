"""Farmer Registry lookup configuration; private material is read only from mounted files."""
from dataclasses import fields
import json
import os
from pathlib import Path

from .lookup import FarmerLookup, LookupConfig, RecordContract
from .profile import FarmerReferenceError

_SETTING_PREFIX = "REGISTRY_FARMER_REFERENCE_"


def setting(name, default=None):
    """The one place the Farmer lookup environment variables are read."""
    return os.environ.get(_SETTING_PREFIX + name) or default


def configured_lookup():
    def required(name):
        value = setting(name, "").strip()
        if not value:
            raise FarmerReferenceError("FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED",
                                       _SETTING_PREFIX + name + " is not set")
        return value
    step = "the record contract"
    try:
        try:
            contract_data = json.loads(Path(required("RECORD_CONTRACT_FILE")).read_text(encoding="utf-8"))
        except ValueError as error:
            if isinstance(error, FarmerReferenceError):
                raise
            step = "the record contract file is not valid JSON"
            raise
        names = {field.name for field in fields(RecordContract)}
        if not isinstance(contract_data, dict):
            step = "the record contract is not a JSON object"
            raise ValueError
        unknown = sorted(set(contract_data) - names)
        if unknown:
            step = "the record contract has unknown keys " + ",".join(unknown)
            raise ValueError
        contract = RecordContract(**contract_data)
        bad = [field.name for field in fields(RecordContract)
               if not (isinstance(getattr(contract, field.name), str) and getattr(contract, field.name)
                       and all(getattr(contract, field.name).split(".")))]
        if bad:
            step = "the record contract has an empty or malformed path for " + ",".join(bad)
            raise ValueError
        step = "the lookup settings and key files"
        config = LookupConfig(url=required("DCI_URL"), sender_id=required("SENDER_ID"),
            source_id=required("SOURCE_ID"), signing_key=Path(required("SIGNING_KEY_FILE")).read_text(),
            signing_kid=required("SIGNING_KID"), source_public_key=Path(required("SOURCE_PUBLIC_KEY_FILE")).read_text(),
            source_kid=required("SOURCE_KID"), consent_audience=required("CONSENT_AUDIENCE"),
            consent_controller=required("CONSENT_CONTROLLER"), consent_purpose=required("CONSENT_PURPOSE"),
            consent_scopes=tuple(value.strip() for value in required("CONSENT_SCOPES").split(",") if value.strip()),
            algorithm=setting("SIGNING_ALGORITHM", "RS256"),
            source_algorithm=setting("SOURCE_ALGORITHM", "RS256"))
        return FarmerLookup(config, contract)
    except FarmerReferenceError:
        raise
    except (OSError, ValueError, TypeError, AttributeError) as error:
        raise FarmerReferenceError("FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED",
                                   f"{step}: {type(error).__name__}") from None
