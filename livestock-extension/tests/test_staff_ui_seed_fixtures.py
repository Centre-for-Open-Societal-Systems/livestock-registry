"""Keep the staff UI fixtures synchronized with the checked-in SQL seeds."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SEED = ROOT / "livestock-extension/src/openg2p_registry_livestock_extension/meta_data/register-metadata/g2p_register_sections.sql"
FIXTURES = ROOT / "ui/staff-ui/tests/fixtures"
SECTION_IDS = (
    "livestock_animal_details_section_01",
    "livestock_breeding_details_section_01",
    "livestock_vaccination_details_section_01",
    "livestock_farmer_livestock_records_section_01",
)


def _sql_rows(text: str) -> list[list[str]]:
    position = text.index("VALUES") + len("VALUES")
    rows: list[list[str]] = []
    while True:
        while position < len(text) and text[position] in " \t\r\n,":
            position += 1
        if position >= len(text) or text[position] != "(":
            return rows
        position += 1
        values: list[str] = []
        token: list[str] = []
        quoted = False
        depth = 0
        while position < len(text):
            char = text[position]
            if quoted:
                token.append(char)
                if char == "'" and position + 1 < len(text) and text[position + 1] == "'":
                    token.append(text[position + 1])
                    position += 2
                    continue
                if char == "'":
                    quoted = False
            elif char == "'":
                quoted = True
                token.append(char)
            elif char == "(":
                depth += 1
                token.append(char)
            elif char == ")":
                if depth == 0:
                    values.append("".join(token).strip())
                    position += 1
                    break
                depth -= 1
                token.append(char)
            elif char == "," and depth == 0:
                values.append("".join(token).strip())
                token.clear()
            else:
                token.append(char)
            position += 1
        rows.append(values)


def _unquote(value: str) -> str:
    return value[1:-1].replace("''", "'")


def test_staff_ui_section_fixtures_match_the_seed_sql() -> None:
    rows = _sql_rows(SEED.read_text(encoding="utf-8"))
    seeded = {_unquote(row[1]): row for row in rows if len(row) > 10}
    for section_id in SECTION_IDS:
        row = seeded[section_id]
        actual = {
            "section": json.loads(_unquote(row[10])),
            "sectionId": section_id,
            "sectionRegisterId": _unquote(row[2]),
        }
        fixture = json.loads((FIXTURES / f"{section_id}.json").read_text(encoding="utf-8"))
        assert fixture == actual, f"{section_id} UI fixture differs from {SEED}"
