"""Guard: the Livestock XLSForm takes a 10-digit Farmer ID, under the version the location tool expects.

ODK Central refuses a new form definition that reuses a published version, so a change to the form needs a new one.
The workbook is read with the standard library because the source checks do not install openpyxl.
"""

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
FORM = ROOT / "odk/livestock_registry.xlsx"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def sheet(name):
    """The sheet's rows as {column header: text}."""
    with zipfile.ZipFile(FORM) as book:
        def xml(part):
            return ElementTree.fromstring(book.read(part))

        strings = []
        if "xl/sharedStrings.xml" in book.namelist():
            strings = ["".join(t.text or "" for t in item.iter(f"{{{NS['m']}}}t"))
                       for item in xml("xl/sharedStrings.xml")]
        targets = {r.get("Id"): r.get("Target") for r in xml("xl/_rels/workbook.xml.rels")}
        sheet_id = next(s.get(REL_ID) for s in xml("xl/workbook.xml").iterfind(".//m:sheet", NS)
                        if s.get("name") == name)
        part = targets[sheet_id].lstrip("/")
        rows = []
        for row in xml(part if part.startswith("xl/") else f"xl/{part}").iterfind(".//m:row", NS):
            cells = {}
            for cell in row.iterfind("m:c", NS):
                value = cell.findtext("m:v", default="", namespaces=NS)
                if cell.get("t") == "s":
                    value = strings[int(value)]
                elif cell.get("t") == "inlineStr":
                    value = "".join(t.text or "" for t in cell.iter(f"{{{NS['m']}}}t"))
                cells[re.match("[A-Z]+", cell.get("r")).group()] = value
            rows.append(cells)
    header = rows[0]
    return [{header[column]: value for column, value in row.items() if column in header} for row in rows[1:]]


def test_farmer_id_is_required_and_takes_exactly_ten_digits():
    question = next(row for row in sheet("survey") if row.get("name") == "farmer_id")
    assert question["required"] == "yes"
    pattern = re.fullmatch(r"regex\(\., '(.+)'\)", question["constraint"]).group(1)
    assert re.search(pattern, "FR-0123456789")
    for refused in ("FR-012345678", "FR-01234567890", "FR-012345678901", "FR-01234abcde"):
        assert not re.search(pattern, refused), refused
    assert "10 digits" in question["constraint_message"]


def test_form_version_matches_the_location_tool():
    tool = (ROOT / "odk/tools/build_location_media.py").read_text(encoding="utf-8")
    assert sheet("settings")[0]["version"] == re.search(r'^VERSION = "(v\d+)"$', tool, re.M).group(1)
