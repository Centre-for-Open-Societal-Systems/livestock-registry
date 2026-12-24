"""The event, animal, vaccine schedule and ear tag replacement dialogs say in their section metadata what must
be filled in.

The staff form marks those fields, and the intake rules (required_intake.py) refuse a row without them on every
intake channel. The register domain services no longer repeat the list.
"""

import importlib
import os

import pytest
from seed_rows import sections, translations

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
rf = importlib.import_module(PACKAGE + ".required_fields")

ANIMAL = {"species": "CATTLE", "breed": "BREED_CATTLE_BORAN", "gender": "SEX_FEMALE", "health_status": "HEALTHY",
          "registration_date": "2026-10-01"}
EVENT = {"ear_tag_id": "ET0000000013"}
DISEASE = {**EVENT, "event_type": "DISEASE", "disease_type": ["anthrax"], "date_onset": "2026-10-01",
           "is_notifiable": False}
RECOVERY = {**EVENT, "event_type": "RECOVERY", "date_resolution": "2026-10-05"}
VACCINATION = {**EVENT, "vaccine_type": "VACCINE_TYPE_BLACKLEG", "vaccination_date": "2026-10-01"}
VITAL = {**EVENT, "event_type": "MORTALITY", "event_date": "2026-10-01"}
VITAL_DISEASE = {**VITAL, "event_type": "DISEASE", "disease_type": ["anthrax"], "is_notifiable": False}
BIRTH = {**VITAL, "event_type": "BIRTH", "offspring_count": 1, "offspring_gender": "SEX_MALE"}
BREEDING = {**EVENT, "event_type": "NATURAL", "pregnancy_confirmed": False}
SCHEDULE = {"vaccine_name": "VACCINE_TYPE_BLACKLEG", "species": "CATTLE", "interval_days": 180}
RETAGGING = {**EVENT, "new_ear_tag_id": "ET0000000014", "reason": "LOST", "retag_date": "2026-10-01",
             "approving_officer": "Aster", "justification": "Tag lost"}

# section, a complete row, the fields a row of that kind cannot do without
ROWS = [
    ("animal_details", ANIMAL, ["species", "breed", "gender", "health_status", "registration_date"]),
    ("health_event_details", DISEASE, ["ear_tag_id", "event_type", "disease_type", "date_onset"]),
    ("health_event_details", {**EVENT, "event_type": "INJURY", "date_onset": "2026-10-01", "is_notifiable": False},
     ["date_onset"]),
    ("health_event_details", {**EVENT, "event_type": "TREATMENT", "date_onset": "2026-10-01"}, ["date_onset"]),
    ("health_event_details", RECOVERY, ["date_resolution"]),
    ("vaccination_details", VACCINATION, ["ear_tag_id", "vaccine_type", "vaccination_date"]),
    ("vital_event_details", VITAL, ["ear_tag_id", "event_type", "event_date"]),
    ("vital_event_details", VITAL_DISEASE, ["disease_type"]),
    ("vital_event_details", BIRTH, ["offspring_count", "offspring_gender"]),
    ("breeding_details", BREEDING, ["ear_tag_id", "event_type"]),
    ("vaccine_schedule_details", SCHEDULE, ["vaccine_name", "species", "interval_days"]),
    ("retagging_details", RETAGGING,
     ["ear_tag_id", "new_ear_tag_id", "reason", "retag_date", "approving_officer", "justification"]),
]


def section(name):
    (found,) = [schema for key, schema in sections().items() if key.startswith(f"livestock_{name}_section")]
    return found


def problems(name, row):
    return rf.section_problems(section(name), True, [row], {}, translations())


def label(name, field):
    (column,) = [c for c in rf.table_of(section(name))["widget-data-columns"] if c.get("column-key") == field]
    return rf.Words(translations()).label(column, field)


@pytest.mark.parametrize("name, row, fields", ROWS, ids=[f"{r[0]}-{r[1].get('event_type', 'row')}" for r in ROWS])
def test_a_row_without_a_required_field_is_refused_by_name(name, row, fields):
    assert problems(name, row) == []
    for field in fields:
        for empty in (None, "", []):
            found = problems(name, {**row, field: empty})
            assert any(label(name, field) in sentence for sentence in found), (field, empty, found)


@pytest.mark.parametrize("name, row, field", [
    ("health_event_details", DISEASE, "date_resolution"),
    ("health_event_details", RECOVERY, "date_onset"),
    ("health_event_details", RECOVERY, "disease_type"),
    ("vital_event_details", VITAL, "disease_type"),
    ("vital_event_details", VITAL, "offspring_count"),
])
def test_a_field_of_another_kind_of_event_is_not_asked(name, row, field):
    assert problems(name, {**row, field: None}) == []


def test_the_vaccine_schedule_dialog_refuses_an_interval_below_one_day():
    (column,) = [c for c in rf.table_of(section("vaccine_schedule_details"))["widget-data-columns"]
                 if c.get("column-key") == "interval_days"]
    assert column["widget-data-validation"] == {"min": 1}
