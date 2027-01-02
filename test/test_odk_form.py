"""Guard: the Livestock XLSForm takes a 10-digit Farmer ID, checks event dates as the registry does, under the
version the location tool expects.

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


def question(name):
    return next(row for row in sheet("survey") if row.get("name") == name and row.get("type") == "date")


def test_event_dates_are_not_before_the_animals_date_of_birth():
    for name in ("date_onset", "date_resolution", "vaccination_date", "date", "breeding_date"):
        assert "(../../date_of_birth = '' or . >= ../../date_of_birth)" in question(name)["constraint"], name
        assert "date of birth" in question(name)["constraint_message"], name
    for name in ("vital_date_onset", "vital_date_resolution"):
        assert "(../../../date_of_birth = '' or . >= ../../../date_of_birth)" in question(name)["constraint"], name


def test_a_pregnancy_is_not_confirmed_before_the_breeding():
    rule = question("pregnancy_confirmation_date")
    assert "(${breeding_date} = '' or . >= ${breeding_date})" in rule["constraint"]
    assert "before the breeding date" in rule["constraint_message"]


def test_the_same_event_is_not_entered_twice_for_one_animal():
    rules = {
        "date_onset": "count(../../health_events[event_type = current()/../event_type and disease_type = "
                      "current()/../disease_type and date_onset = current()/.]) = 1",
        "date_resolution": "count(../../health_events[event_type = 'recovery' and date_resolution = current()/.]) = 1",
        "vaccination_date": "count(../../vaccinations[vaccine = current()/../vaccine and vaccination_date = current()/.]) = 1",
        "breeding_date": "count(../../breeding_events[breeding_event_type = current()/../breeding_event_type "
                         "and breeding_date = current()/.]) = 1",
        "vital_date_onset": "count(../../../vital_events[vital_event_type = 'disease' and disease_details/disease_type "
                            "= current()/../disease_type and disease_details/vital_date_onset = current()/.]) = 1",
    }
    for name, rule in rules.items():
        assert rule in question(name)["constraint"], name


def test_two_different_diseases_on_the_same_day_are_allowed():
    """The duplicate rule compares the disease too, as the registry's check does."""
    assert "disease_type = current()/../disease_type" in question("date_onset")["constraint"]


def test_current_is_only_used_as_the_start_of_a_path():
    """JavaRosa (ODK Collect) evaluates current() only as the start of a path; a bare current() stops the form
    with XPathUnhandledException when the question is answered. ODK Validate does not catch it."""
    for row in sheet("survey"):
        for column in ("constraint", "relevant", "calculation", "choice_filter"):
            text = row.get(column) or ""
            assert not re.search(r"current\(\)(?!/)", text), (row.get("name"), column)


def test_a_deceased_animal_takes_no_events_and_was_born_before_today():
    dob = next(row for row in sheet("survey") if row.get("name") == "date_of_birth" and "${health_status}" in row.get("constraint", ""))
    assert "(${health_status} != 'deceased' or . < today())" in dob["constraint"]
    for name in ("event_type", "vaccine", "breeding_event_type"):
        rule = next(row for row in sheet("survey") if row.get("name") == name)
        assert "../../health_status != 'deceased'" in rule["constraint"], name
        assert "deceased" in rule["constraint_message"] or "alive" in rule["constraint_message"], name


def test_one_mortality_can_be_entered():
    """At answer time the count does not include the answer itself, so "= 1" refused every mortality."""
    rule = next(row for row in sheet("survey") if row.get("name") == "vital_event_type")
    assert rule["constraint"].endswith("count(../../vital_events[vital_event_type = 'mortality']) <= 1")
