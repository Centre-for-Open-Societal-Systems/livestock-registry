"""The platform, not this extension, refuses a species, breed, vaccine or disease code that is not in Master Data.

The extension keeps no "is this code on its list" check of its own, so these tests run the platform's code against
the seeded section schemas: the intake save the staff API and the ingestion worker (ODK, File Import, partner data)
both call, and the change-request validation the staff API and the worker both call. Only Master Data and the
database reads around them are replaced. The domain service is replaced by a marker: a value the platform lets
through reaches it, a refused one never does.
"""

import asyncio
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException
from openg2p_registry_core.helpers import master_data_client
from openg2p_registry_core.services import g2p_attribute_value_validator as platform_validator
from openg2p_registry_core.services import intake_form_data_service as platform_intake
from openg2p_registry_core.services.g2p_register_change_request_service import G2PRegisterChangeRequestService

from seed_rows import rows, widgets

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
pytestmark = pytest.mark.skipif("livestock" not in PACKAGE, reason="livestock code lists")

EXTENSION = Path(__file__).resolve().parents[1] / "src/openg2p_registry_livestock_extension"
REPO = EXTENSION.parents[2]

CODES = {
    "LIVESTOCK_SPECIES": {"CATTLE", "GOATS"},
    "LIVESTOCK_BREED": {"BREED_CATTLE_BORAN", "BREED_LOCAL"},
    "VACCINE_TYPE": {"VACCINE_TYPE_ANTHRAX_CATTLE"},
    "LIVESTOCK_DISEASE": {"anthrax", "fmd"},
}

# (section, field, its list, a code on the list)
CODED_FIELDS = [
    ("ls_animal_details", "species", "LIVESTOCK_SPECIES", "CATTLE"),
    ("ls_animal_details", "breed", "LIVESTOCK_BREED", "BREED_LOCAL"),
    ("ls_vaccination_details", "vaccine_type", "VACCINE_TYPE", "VACCINE_TYPE_ANTHRAX_CATTLE"),
    ("ls_health_event_details", "disease_type", "LIVESTOCK_DISEASE", "anthrax"),
    ("ls_vital_event_details", "disease_type", "LIVESTOCK_DISEASE", "fmd"),
    ("ls_vital_event_details", "offspring_breed", "LIVESTOCK_BREED", "BREED_LOCAL"),
]


class PlatformAcceptedTheValues(Exception):
    pass


class MarkerDomainService:
    async def validate_domain_attributes(self, records):
        raise PlatformAcceptedTheValues


@pytest.fixture(autouse=True)
def master_data(monkeypatch):
    class MasterData:
        async def all_list_codes(self):
            return CODES, {}

    monkeypatch.setattr(master_data_client, "get_master_data_client", MasterData)
    validator = object.__new__(platform_validator.G2PAttributeValueValidator)
    monkeypatch.setattr(platform_validator.G2PAttributeValueValidator, "get_component", lambda: validator)
    # On in every deployment; test_every_server_of_the_chart_checks_coded_values holds the chart to it.
    monkeypatch.setattr(
        platform_validator, "_config", SimpleNamespace(validate_attribute_values=True, master_data_read_mode="api")
    )


def section(mnemonic):
    (row,) = [r for r in rows("g2p_register_sections") if r["section_mnemonic"] == mnemonic]
    return SimpleNamespace(
        section_id=row["section_id"],
        section_register_id=row["section_register_id"],
        section_ui_schema=json.loads(row["section_ui_schema"]),
    )


def save_intake_section(monkeypatch, mnemonic, records):
    """Core's intake section save, as POST save_intake_form_submission and the ingestion worker run it."""
    seeded = section(mnemonic)
    service = object.__new__(platform_intake.G2PIntakeFormDataService)

    async def submission(*args, **kwargs):
        return SimpleNamespace(submission_id="submission")

    async def seeded_section(*args, **kwargs):
        return seeded

    async def intake_class(*args, **kwargs):
        return None

    async def definition(*args, **kwargs):
        return SimpleNamespace(register_mnemonic="any")

    monkeypatch.setattr(service, "_get_or_create_draft_submission", submission, raising=False)
    monkeypatch.setattr(service, "_get_section_or_error", seeded_section, raising=False)
    monkeypatch.setattr(service, "_resolve_intake_form_class", intake_class, raising=False)
    monkeypatch.setattr(service, "_get_register_definition", definition, raising=False)
    factory = SimpleNamespace(get_domain_service=lambda mnemonic: MarkerDomainService())
    monkeypatch.setattr(platform_intake.G2PRegisterDomainFactory, "get_component", lambda: factory)

    asyncio.run(service.save_intake_form_submission_with_session(
        submission_id=None, section_id=seeded.section_id, section_payload=records,
        section_register_id=seeded.section_register_id, form_id="form", register_id="register",
        created_by="test", session=None))


def validate_change_request(monkeypatch, mnemonic, records):
    """Core's change-request validation, as the staff API and the ingestion worker run it."""
    service = object.__new__(G2PRegisterChangeRequestService)
    monkeypatch.setattr(
        service, "_get_domain_service_by_register_mnemonic", lambda name: MarkerDomainService(), raising=False
    )
    asyncio.run(service._validate_domain_attributes(records, "any", section(mnemonic).section_ui_schema))


CHANNELS = [save_intake_section, validate_change_request]


def assert_refused(refusal, field, list_code, bad):
    assert f"{field}='{bad}' is not a value of {list_code}" in refusal.value.message


@pytest.mark.parametrize("validate", CHANNELS)
@pytest.mark.parametrize("mnemonic,field,list_code,good", CODED_FIELDS)
def test_a_code_that_is_not_on_its_list_is_refused(monkeypatch, validate, mnemonic, field, list_code, good):
    with pytest.raises(G2PRegistryException) as refusal:
        validate(monkeypatch, mnemonic, [{field: "NOT_A_CODE", "edit_action": "ADD"}])
    assert_refused(refusal, field, list_code, "NOT_A_CODE")


@pytest.mark.parametrize("validate", CHANNELS)
@pytest.mark.parametrize("mnemonic,field,list_code,good", CODED_FIELDS)
def test_a_code_on_its_list_passes_the_platform(monkeypatch, validate, mnemonic, field, list_code, good):
    with pytest.raises(PlatformAcceptedTheValues):
        validate(monkeypatch, mnemonic, [{field: good, "edit_action": "ADD"}])


@pytest.mark.parametrize("validate", CHANNELS)
def test_every_disease_of_a_list_is_checked(monkeypatch, validate):
    with pytest.raises(G2PRegistryException) as refusal:
        validate(monkeypatch, "ls_health_event_details", [{"disease_type": ["anthrax", "NOT_A_CODE"]}])
    assert_refused(refusal, "disease_type", "LIVESTOCK_DISEASE", "NOT_A_CODE")


def test_every_seeded_section_holding_one_of_these_codes_names_its_list():
    """The platform only checks a field whose widget names a list: a new section must name it too."""
    lists = {field: list_code for _, field, list_code, _ in CODED_FIELDS}
    checked = set()
    for row in rows("g2p_register_sections"):
        if not row.get("section_ui_schema"):
            continue
        schema = json.loads(row["section_ui_schema"])
        field_map = platform_validator.G2PAttributeValueValidator.field_map_from_ui_schema(schema)
        for widget in widgets(schema):
            path = widget.get("widget-data-path")
            field = widget.get("column-key") or (path.rsplit(".", 1)[-1] if isinstance(path, str) else None)
            if field in lists:
                assert field_map.get(field) == lists[field], (row["section_mnemonic"], field)
                checked.add((row["section_mnemonic"], field))
    assert {(mnemonic, field) for mnemonic, field, _, _ in CODED_FIELDS} <= checked


# File Import: the seeded template turns one CSV row into the sections the import worker saves.

IMPORT_ROW = {
    "farmer_id": "FR-0000000001", "ear_tag_id": "ET0000000013", "species": "CATTLE", "breed": "BREED_LOCAL",
    "date_of_birth": "2020-01-01", "gender": "SEX_FEMALE", "health_status": "HEALTHY",
    "vaccination_status": "NONE", "registration_date": "2026-10-29",
}


@pytest.mark.parametrize("field,list_code", [("species", "LIVESTOCK_SPECIES"), ("breed", "LIVESTOCK_BREED")])
def test_an_imported_row_with_an_unknown_code_is_refused(monkeypatch, field, list_code):
    """A file row carries one animal and no events, so species and breed are the codes it can get wrong."""
    template = (EXTENSION / "templates/livestock_file_import_intake.j2").read_text(encoding="utf-8")
    sections = json.loads(Environment().from_string(template).render(
        expanded={**IMPORT_ROW, field: "NOT_A_CODE"}))
    with pytest.raises(G2PRegistryException) as refusal:
        save_intake_section(monkeypatch, "ls_animal_details", sections["ls_animal_details"])
    assert_refused(refusal, field, list_code, "NOT_A_CODE")


# ODK: the seeded template turns a submission into the sections the ingestion worker saves, events included.

def set_everywhere(node, key, value):
    """Set ``key`` wherever a submission carries it; the number of places set."""
    found = 0
    if isinstance(node, dict):
        for name in node:
            if name == key:
                node[name] = value
                found += 1
            else:
                found += set_everywhere(node[name], key, value)
    elif isinstance(node, list):
        found += sum(set_everywhere(item, key, value) for item in node)
    return found


@pytest.mark.parametrize("answer,mnemonic,field,list_code", [
    ("vaccine", "ls_vaccination_details", "vaccine_type", "VACCINE_TYPE"),
    ("disease_type", "ls_health_event_details", "disease_type", "LIVESTOCK_DISEASE"),
])
def test_an_odk_submission_with_an_unknown_code_is_refused(monkeypatch, answer, mnemonic, field, list_code):
    template = Environment().from_string(
        (EXTENSION / "templates/odk_to_livestock_intake.j2").read_text(encoding="utf-8"))
    submissions = json.loads((REPO / "odk/sample_submissions.json").read_text(encoding="utf-8"))["value"]
    for submission in submissions:
        if not set_everywhere(submission, answer, "not_a_code"):
            continue
        records = json.loads(template.render(expanded=submission))[mnemonic]
        records = [record for record in records if record.get(field)]
        if records:
            break
    else:
        pytest.fail(f"no sample submission carries {answer}")
    with pytest.raises(G2PRegistryException) as refusal:
        save_intake_section(monkeypatch, mnemonic, records)
    assert f"is not a value of {list_code}" in refusal.value.message
    assert "not_a_code" in refusal.value.message.lower()


def test_every_server_of_the_chart_checks_coded_values():
    """The platform's check is off unless a server is told otherwise, and nothing else refuses an unknown code."""
    yaml = pytest.importorskip("yaml")
    values = yaml.safe_load((REPO / "helm/openg2p-livestock-registry/values.yaml").read_text(encoding="utf-8"))
    settings = {}

    def walk(node, path):
        if isinstance(node, dict):
            for key, value in node.items():
                if str(key).endswith("_VALIDATE_ATTRIBUTE_VALUES"):
                    settings[".".join(path + (key,))] = value
                walk(value, path + (str(key),))

    walk(values, ())
    servers = {name.rsplit(".", 1)[-1] for name, value in settings.items() if value == "true"}
    assert {"REGISTRY_STAFF_PORTAL_API_VALIDATE_ATTRIBUTE_VALUES",
            "REGISTRY_PARTNER_API_VALIDATE_ATTRIBUTE_VALUES",
            "REGISTRY_CELERY_WORKERS_VALIDATE_ATTRIBUTE_VALUES",
            "REGISTRY_CORE_VALIDATE_ATTRIBUTE_VALUES"} <= servers
    assert set(settings.values()) == {"true"}
