"""The Farmer and Fayda ID formats the livestock registry accepts.

The Farmer ID (FR- plus 10 digits, or 12 for older IDs) links a record to its farmer. A
Fayda ID is optional: a 12-digit FIN or a 16-digit FAN, kept apart and never converted.
"""
from __future__ import annotations

from collections.abc import Mapping
import re


class FarmerReferenceError(ValueError):
    """Stable diagnostic without Farmer identifiers or personal values.

    ``detail`` is an optional short technical reason for the administrator (a setting name, a status
    code or an exception class); it never holds a Farmer value, a key or a token.
    """

    def __init__(self, code, detail=None):
        super().__init__(code)
        self.detail = detail


IDENTITY_FIELDS = ("farmer_id", "fayda_fan_id", "fayda_fin")


def normalize_farmer_id(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"FR-(?:[0-9]{10}|[0-9]{12})", value.strip()):
        raise FarmerReferenceError("FARMER_REFERENCE_INVALID_FARMER_ID")
    return value.strip()


def normalize_uid(value: object) -> str:
    # Whitespace used for display is permitted; numbers are refused because
    # numeric coercion would discard leading zeros.
    uid = "".join(value.split()) if isinstance(value, str) else ""
    if not re.fullmatch(r"[0-9]{16}", uid):
        raise FarmerReferenceError("FARMER_REFERENCE_INVALID_UID")
    return uid


def normalize_fin(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{12}", value.strip()):
        raise FarmerReferenceError("FIN (Fayda ID): enter exactly 12 digits. Use the FAN field for a 16-digit FAN")
    return value.strip()


def intake_identity(record: Mapping) -> dict:
    """The declared IDs, normalized; blank ones are left out. At least one is required."""
    result = {}
    for field, normalizer in (("farmer_id", normalize_farmer_id),
                              ("fayda_fan_id", normalize_uid), ("fayda_fin", normalize_fin)):
        value = record.get(field)
        if value is not None and (not isinstance(value, str) or value.strip()):
            result[field] = normalizer(value)
    if not result:
        raise FarmerReferenceError("FARMER_REFERENCE_FARMER_ID_REQUIRED")
    return result


def matches_declared_identity(declared: Mapping, actual: Mapping) -> bool:
    return all(actual.get(field) == value for field, value in intake_identity(declared).items())


def validate_identity_fields(record: dict) -> None:
    """Normalize the ID fields present in a draft; blank ones stay blank."""
    for field, normalizer in (("farmer_id", normalize_farmer_id), ("fayda_fan_id", normalize_uid), ("fayda_fin", normalize_fin)):
        if record.get(field) not in (None, ""):
            record[field] = normalizer(record[field])
