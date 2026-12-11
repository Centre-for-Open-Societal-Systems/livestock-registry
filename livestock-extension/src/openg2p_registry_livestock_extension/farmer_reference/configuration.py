"""Farmer Registry lookup configuration; private material is read only from mounted files."""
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
    # The mapping of the Farmer Registry's answer onto Livestock's fields is part of the code
    # (RecordContract); a stale contract file or value from an earlier release cannot change it.
    contract = RecordContract()
    step = "the lookup settings and key files"
    try:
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
