"""Domain service logs name a record by its internal id: no ear tag, identifier, payload or other record content.

Audit, reminder and outbreak-alert modules are outside this check.
"""

import ast
from pathlib import Path

SERVICES = Path(__file__).resolve().parents[1] / "src/openg2p_registry_livestock_extension"
OUTSIDE = ("audit_", "reminder", "outbreak")
LEVELS = {"debug", "info", "warning", "error", "exception", "critical"}
# Variables and attributes that carry a record, or something that identifies an animal or a person.
CONTENT = {
    "ear_tag_id", "secondary_identifier", "old_tag", "new_tag", "created_tags", "identifiers", "flagged",
    "payload", "record", "records", "row", "rows", "incoming_data", "farmer_id", "fayda_fan_id", "fayda_fin",
    "mobile_number", "error",
}


def logged_names(call):
    """The variables and attributes a log call writes, the message itself left out."""
    values = [
        value for value in [*call.args, *(keyword.value for keyword in call.keywords)]
        # len(rows) logs how many, not what.
        if not (isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == "len")
    ]
    for value in values:
        for node in ast.walk(value):
            # type(error).__name__ names the kind of failure, not what it carried.
            if isinstance(node, ast.Attribute) and node.attr == "__name__":
                break
            # row.internal_record_id logs an id, not the row.
            if isinstance(node, ast.Attribute):
                yield node.attr
            elif isinstance(node, ast.Name) and not any(
                isinstance(parent, ast.Attribute) and parent.value is node for parent in ast.walk(value)
            ):
                yield node.id


def test_no_log_call_writes_record_content():
    found = []
    for path in sorted(SERVICES.rglob("*.py")):
        relative = path.relative_to(SERVICES).as_posix()
        if relative.startswith("farmer_reference/") or any(part in path.name for part in OUTSIDE):
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in LEVELS
                    and isinstance(node.func.value, ast.Name) and node.func.value.id in ("_logger", "logger")):
                names = sorted(set(logged_names(node)) & CONTENT)
                if names:
                    found.append(f"{relative}:{node.lineno} logs {', '.join(names)}")
    assert found == []
