"""Identifier and contact formats the Farmer, Livestock and event services share.

Each format was once written out in several services. It lives here once, with no platform import, so
the behaviour tests load it on its own. Nothing here changes what a service accepts, stores or says:
the services keep their own normalisation and their own messages.

The Farmer ID check of the domain services upper-cases before matching, so a lower-case `fr-` prefix is
accepted there and the text is stored as typed. The normalize_* functions, which the field rules and Submit
use, match the raw text and refuse it.
"""
import re

# Farmer Registry IDs use FR- followed by exactly 10 digits. Any other length is rejected.
FARMER_ID_PATTERN = re.compile(r"FR-[0-9]{10}")

# Ethiopian mobile numbers only, matching _check_mobile_numbers in gen1's
# g2p_crop_registry/model/crop_registry.py: +251 or a leading 0, followed by
# 7 or 9 (the only leading digits Ethiopian mobile numbers use) and 8 more
# digits, e.g. +251911223344 or 0911223344.
MOBILE_NUMBER_PATTERN = re.compile(r"^(\+251[79]\d{8}|0[79]\d{8})$")

# A national ear tag: ET followed by exactly 10 digits (group 1 is the number). Case-sensitive; the
# services upper-case the text first where they accept any case.
EAR_TAG_PATTERN = re.compile(r"^ET(\d{10})$")
EAR_TAG_ANY_CASE_PATTERN = re.compile(EAR_TAG_PATTERN.pattern, re.IGNORECASE)

FARMER_ID_MESSAGE = (
    "Farmer ID: enter FR- followed by exactly 10 digits, "
    "for example FR-1234567890"
)


def title_case_label(field: str) -> str:
    """Field name as the officer sees it: mobile_number -> Mobile Number.

    Not domain_validation_utils.field_label, which has its own overrides and sentence case."""
    return field.replace("_", " ").title()


def mobile_number_message(field: str) -> str:
    return (
        f"{title_case_label(field)}: enter an Ethiopian mobile number, "
        "for example +251911223344 or 0911223344"
    )


def is_farmer_id(value) -> bool:
    return bool(FARMER_ID_PATTERN.fullmatch(str(value).strip().upper()))


def normalize_farmer_id(value) -> str | None:
    """The Farmer ID, trimmed; None when it is not one."""
    text = value.strip() if isinstance(value, str) else ""
    return text if FARMER_ID_PATTERN.fullmatch(text) else None


def normalize_fin(value) -> str | None:
    """A 12-digit Fayda FIN, trimmed; None when it is not one."""
    text = value.strip() if isinstance(value, str) else ""
    return text if re.fullmatch(r"[0-9]{12}", text) else None


def normalize_uid(value) -> str | None:
    """A 16-digit Fayda FAN without its display spaces; None when it is not one. A number is
    refused, because it would have lost its leading zeros."""
    text = "".join(value.split()) if isinstance(value, str) else ""
    return text if re.fullmatch(r"[0-9]{16}", text) else None


def is_mobile_number(value) -> bool:
    return bool(MOBILE_NUMBER_PATTERN.match(str(value).strip()))
