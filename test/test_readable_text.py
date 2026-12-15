"""Nothing staff read in the Livestock registry is a code.

Reads the metadata the registry is built from (no database): the section JSON
that defines every form and table, the English translations, and the overlay
that rewrites code labels. A label, option, placeholder, title or message that
still shows an underscore or an ALL CAPS code fails here, as does a
validation message in the extension that names a field by its key.
"""
import ast
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "livestock-extension/tests"))
import seed_rows  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "livestock-extension/src/openg2p_registry_livestock_extension"
META = PACKAGE / "meta_data"

# Known short forms (DOVAR and LITS are source systems) and the date format
# mask are allowed to stay in capitals.
ALLOWED = {"ID", "FAN", "FIN", "GPS", "DA", "ODK", "AI", "DD/MM/YYYY", "ET", "DOVAR", "LITS"}
TEXT_KEYS = {
    "widget-label", "label", "display_label", "widget-data-placeholder", "widget-placeholder",
    "section-title", "widget-data-dialog-title-add", "widget-data-dialog-title-edit",
    "patternMessage", "notBeforeFieldMessage", "minDateMessage",
}


def literals(text):
    """The single-quoted SQL string literals of a script, comments skipped."""
    i, n = 0, len(text)
    while i < n:
        if text[i] == "'":
            j, buf = i + 1, []
            while j < n:
                if text[j] == "'":
                    if j + 1 < n and text[j + 1] == "'":
                        buf.append("'")
                        j += 2
                        continue
                    break
                buf.append(text[j])
                j += 1
            yield "".join(buf)
            i = j + 1
        elif text[i:i + 2] == "--":
            while i < n and text[i] != "\n":
                i += 1
        else:
            i += 1


def json_in(path):
    for literal in literals(path.read_text(encoding="utf-8")):
        if literal.strip()[:1] in "{[":
            try:
                yield json.loads(literal)
            except ValueError:
                continue


def translations():
    """English translations as seeded."""
    return seed_rows.translations()


def visible_texts():
    shown = translations()
    found = []

    def walk(node, where):
        if isinstance(node, dict):
            for key, value in node.items():
                if isinstance(value, str) and key in TEXT_KEYS:
                    found.append((where, key, shown.get(value, value)))
                else:
                    walk(value, where)
        elif isinstance(node, list):
            for value in node:
                walk(value, where)

    for path in sorted(META.rglob("*.sql")):
        if path.name == "registry_languages.sql":
            continue
        for parsed in json_in(path):
            walk(parsed, path.name)
    return found


def looks_like_code(text):
    words = re.findall(r"[A-Za-z0-9/]+", text)
    if "_" in text:
        return True
    return bool(re.fullmatch(r"[A-Z][A-Z0-9 /&-]{2,}", text)) and text not in ALLOWED and not all(w in ALLOWED for w in words)


def message_text(node):
    """The literal words of a message expression; values looked up inside it
    (record.get("some_key")) are not words."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node.value
    elif isinstance(node, ast.JoinedStr):
        for value in node.values:
            yield from message_text(value)
    elif isinstance(node, ast.BinOp):
        yield from message_text(node.left)
        yield from message_text(node.right)


class ReadableTextTests(unittest.TestCase):
    def test_no_label_option_placeholder_or_message_is_a_code(self):
        bad = sorted({(where, key, text) for where, key, text in visible_texts()
                      if looks_like_code(text) and not text.startswith("validation_")})
        self.assertEqual([], bad)

    def test_translated_messages_have_no_keys(self):
        bad = {k: v for k, v in translations().items()
               if k.startswith(("validation_", "ls_")) and isinstance(v, str) and looks_like_code(v)}
        self.assertEqual({}, bad)

    def test_validation_messages_do_not_name_fields_by_key(self):
        offenders = []
        for path in sorted(PACKAGE.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
                if name not in ("validation_error", "_invalid"):
                    continue
                for part in message_text(node.args[0] if node.args else node):
                    for word in re.findall(r"[A-Za-z0-9]+(?:_[A-Za-z0-9]+)+", part):
                        offenders.append(f"{path.name}:{node.lineno}: {word}")
        self.assertEqual([], offenders)


if __name__ == "__main__":
    unittest.main()
