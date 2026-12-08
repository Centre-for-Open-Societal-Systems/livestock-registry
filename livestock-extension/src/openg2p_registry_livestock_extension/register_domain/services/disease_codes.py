"""Disease type is a list of LIVESTOCK_DISEASE codes (a health or vital event can name several diseases).

A list is what is stored. A single code, or a comma / semicolon / space separated text (a file import cell,
an older client, the DCI feed), is read as a list of one or more codes. Pure Python, so schemas, services
and templates' tests can share it.
"""

import json
import re

_SEPARATORS = re.compile(r"[,;\s]+")


def disease_codes(value) -> list[str]:
    """The codes in `value`, each kept once, in the order given. Empty list for blank."""
    if value is None:
        return []
    if isinstance(value, str):
        items = _SEPARATORS.split(value)
    elif isinstance(value, (list, tuple, set)):
        items = [str(item) for item in value if item is not None]
    else:
        items = [str(value)]
    codes: list[str] = []
    for item in items:
        code = item.strip()
        if code and code not in codes:
            codes.append(code)
    return codes


def coerce_disease_codes(value):
    """Pydantic `before` validator: a text becomes a list; a list or None is left to pydantic."""
    if value is None or isinstance(value, list):
        return value
    return disease_codes(value) or None


def search_word(value) -> str:
    """A payload value as search text: a list of codes is its codes separated by spaces."""
    if isinstance(value, (list, tuple)):
        return " ".join(str(item).strip() for item in value if str(item).strip())
    return str(value or "").strip()


def sorted_codes(value) -> list[str]:
    """The codes of `value` once each (case ignored) and sorted, so the same diseases are always stored as the same list."""
    unique = {code.lower(): code for code in reversed(disease_codes(value))}
    return [unique[key] for key in sorted(unique)]


def normalize_disease_type(record: dict) -> None:
    """Rewrite record["disease_type"] (a list, or a text read as one) as its sorted list of codes; blank becomes None."""
    if "disease_type" in record:
        record["disease_type"] = sorted_codes(record["disease_type"]) or None


def same_diseases_text(codes) -> str:
    """The text a stored, sorted list of `codes` reads as in SQL (jsonb cast to text), lower case.
    Compare it with func.lower(cast(column, String)): the same diseases, whatever the case."""
    return json.dumps(sorted(code.lower() for code in disease_codes(codes)))
