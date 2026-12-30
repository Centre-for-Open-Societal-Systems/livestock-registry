"""The native "Import from file" menu: the Livestock intake form has its own file-import data model whose key
paths, pattern and Jinja template take one flat CSV or Excel row; the ODK connector's model stays as it was.
The custom ImportBatch register it replaces is retired."""
import asyncio
import hashlib
import importlib
import json
import os
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import ChainableUndefined, Environment, Undefined
from jinja2.exceptions import UndefinedError

from seed_rows import rows, sections, widgets
PACKAGE = os.environ.get('REGISTRY_EXTENSION_MODULE', 'openg2p_registry_livestock_extension')
ROOT = Path(importlib.import_module(PACKAGE).__file__).parent
REPO = ROOT.parents[2]
META = ROOT / 'meta_data'

pytestmark = pytest.mark.skipif('livestock' not in PACKAGE, reason='livestock import')

REGISTER = '997676d3-7008-59f9-b23e-613ad79bbb08'
FORM = 'e92e8be1-207f-518e-99c2-8bc21cc1f112'
CONFIG = '5353b3ca-1ee0-550c-a672-978cd478aead'
MODEL = 'file_import_to_livestock_intake'
TEMPLATE = 'livestock_file_import_intake.j2'
IDENTITY = {'farmer_id', 'fayda_id'}
PERSONNEL = {'surveyor_name', 'surveyor_mobile_number', 'supervisor_name', 'supervisor_mobile_number'}
GEO = {'region', 'zone', 'woreda', 'kebele', 'latitude', 'longitude'}
ANIMAL = {'ear_tag_id', 'secondary_identifier', 'species', 'breed', 'quantity', 'weight', 'date_of_birth', 'age',
          'gender', 'health_status', 'vaccination_status', 'registration_date'}
ANIMAL_REQUIRED = {'species', 'breed', 'gender', 'health_status', 'vaccination_status', 'registration_date'}
CHILD_SECTIONS = {'ls_health_event_details', 'ls_vaccination_details',
                  'ls_vital_event_details', 'ls_breeding_details', 'ls_vaccine_schedule_details',
                  'ls_retagging_details', 'ls_import_batch_details'}
IDENTITY_ROW = {'farmer_id': 'FR-0000000001', 'fayda_id': '0000 1234 5678 9012'}
ANIMAL_ROW = {'ear_tag_id': 'ET0000000013', 'species': 'CATTLE', 'breed': 'BREED_LOCAL', 'date_of_birth': '2020-01-01',
              'gender': 'FEMALE', 'health_status': 'HEALTHY', 'vaccination_status': 'UP_TO_DATE',
              'registration_date': '2026-10-29'}
BASE = {**IDENTITY_ROW, **ANIMAL_ROW}
RETIRED_REGISTER = '0fd11be9-83d7-5d2e-9dea-e0653add7059'
ODK_TEMPLATE_SHA256 = 'f76182eaff47cee4f61c271f5b87457ff04f809a4de597a6ea042a690e5c6104'


def sql(folder, name):
    return (META / folder / name).read_text(encoding='utf-8')


# The platform worker renders in ChainableUndefined (a missing key never raises) from 1.2 on, in plain Undefined before.
ENVIRONMENTS = [Undefined, ChainableUndefined]


def render(row, template=TEMPLATE, undefined=Undefined):
    text = (ROOT / 'templates' / template).read_text(encoding='utf-8')
    return json.loads(Environment(undefined=undefined).from_string(text).render(expanded=row))


def test_lekatit_import_validates_against_current_master_data(monkeypatch):
    lists = importlib.import_module(PACKAGE + '.master_data_lists')
    services = importlib.import_module(PACKAGE + '.register_domain.services')
    location = importlib.import_module(PACKAGE + '.register_domain.services.admin_area_sync')
    validation = importlib.import_module(PACKAGE + '.register_domain.services.domain_validation_utils')

    class MasterData:
        async def _load_geo_index(self):
            return {
                '10107101005': {
                    'level_value_id': '10107101005',
                    'level_mnemonic': 'kebele',
                    'level_value_mnemonic': 'Lekatit',
                    'parent_level_value_id': 'ET010108',
                },
                'ET010108': {'level_value_id': 'ET010108', 'level_mnemonic': 'woreda'},
            }

    monkeypatch.setattr(lists, '_client', MasterData)
    service = services.G2PRegisterDomainServiceLivestock()
    source = {**BASE, 'region': 'ET01', 'zone': 'ET0101', 'woreda': 'ET010108'}
    current = render({**source, 'kebele': '10107101005'})['ls_livestock_location']
    assert current[0]['geo_lowest_level_value_id'] == '10107101005'
    asyncio.run(service.validate_domain_attributes(current))
    monkeypatch.setattr(lists, '_geo_label_cache', {})
    row = SimpleNamespace(region=None, zone=None, woreda=None, kebele=None, **current[0])
    asyncio.run(location.sync_admin_area(row))
    assert row.kebele == 'Lekatit'

    retired = render({**source, 'kebele': 'ET01010805'})['ls_livestock_location']
    with pytest.raises(validation.G2PRegistryException, match='Kebele'):
        asyncio.run(service.validate_domain_attributes(retired))


def header():
    return (REPO / 'import-templates' / 'livestock_intake_import_template.csv').read_text(encoding='utf-8').strip().split(',')


def section_widget_ids(section_id):
    """The widget ids of a seeded register section."""
    return {w["widget-id"] for w in widgets(sections()[section_id]) if "widget-id" in w}


def inbound(table):
    return str(rows(table))


def sha256(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def test_import_configuration_has_a_fixed_id_and_points_at_the_form_own_data_model():
    (row,) = [r for r in rows('g2p_registry_import_file_configurations') if r['register_id'] == REGISTER]
    assert row['import_file_configuration_id'] == CONFIG and row['form_id'] == FORM
    assert row['data_model_id'] == MODEL and row['import_file_template_mnemonic'] == 'Livestock intake'
    assert (FORM, REGISTER) in {(r['form_id'], r['register_id']) for r in rows('g2p_intake_form_definitions')}


def test_data_model_key_paths_pattern_and_template_rows_are_seeded_on_the_import_envelope():
    (model,) = [r for r in rows('data_models') if r['data_model_id'] == MODEL]
    assert model['data_model_mnemonic'] == 'FILE_IMPORT_TO_LIVESTOCK_INTAKE'
    (keys,) = [r for r in rows('incoming_model_key_paths') if r['data_model_id'] == MODEL]
    assert keys['key_path_id'] == f'{MODEL}_key_path'
    (pattern,) = [r for r in rows('incoming_model_semantic_patterns') if r['data_model_id'] == MODEL]
    assert pattern['semantic_pattern_id'] == f'{MODEL}_pattern' and 'G2PPassThroughEnricherService' in str(pattern)
    assert f'{MODEL}_document' in inbound('g2p_registry_documents') and f'{MODEL}_template' in inbound('incoming_templates')
    assert (ROOT / 'templates' / TEMPLATE).is_file()


def test_pattern_enricher_is_the_pass_through_and_not_a_dci_or_odk_one():
    enrichers = importlib.import_module(PACKAGE + '.ingestion_pipeline.enricher_services')
    service = enrichers.G2PPassThroughEnricherService()
    payload = {'farmer_id': 'FR-0000000001'}
    assert service.enrich(payload, None) is payload
    (pattern,) = [r for r in rows('incoming_model_semantic_patterns') if r['data_model_id'] == MODEL]
    assert re.findall(r'G2P\w+EnricherService', str(pattern)) == ['G2PPassThroughEnricherService']


def test_the_odk_connector_template_is_pinned_and_names_are_unique():
    assert sha256(ROOT / 'templates' / 'odk_to_livestock_intake.j2') == ODK_TEMPLATE_SHA256
    keys = [r for r in rows('incoming_model_key_paths') if r['data_model_id'] == 'odk_to_livestock_intake']
    assert len(keys) == 1 and "$.body['header','message']" in str(keys[0])
    patterns = [r for r in rows('incoming_model_semantic_patterns') if r['data_model_id'] == 'odk_to_livestock_intake']
    assert 'G2PPassThroughEnricherService' in str(patterns)
    names = [value for r in rows('g2p_registry_documents') for value in r.values()
             if isinstance(value, str) and value.endswith('.j2')]
    assert TEMPLATE in names and TEMPLATE.startswith('livestock_')


def test_blank_file_is_header_only_and_every_column_is_documented():
    path = REPO / 'import-templates' / 'livestock_intake_import_template.csv'
    raw = path.read_bytes()
    assert b'\r' not in raw
    lines = raw.decode('utf-8').splitlines()
    assert len(lines) == 1, 'sample rows belong in openg2p-data'
    columns = lines[0].split(',')
    assert len(columns) == len(set(columns)) and IDENTITY <= set(columns)
    doc = (REPO / 'docs/file-import.md').read_text(encoding='utf-8')
    section = doc.split('## Livestock intake')[1].split('\n## ')[0]
    documented = dict(re.findall(r'^\| `(\w+)` \|[^|]*\|\s*(Yes|No|Conditional) \|', section, re.MULTILINE))
    assert list(documented) == columns
    # The Fayda Alias Number is optional: a farmer without one is found by the Farmer ID alone.
    assert {c for c, required in documented.items() if required == 'Yes'} == {'farmer_id'} | ANIMAL_REQUIRED
    assert {c for c, required in documented.items() if required == 'Conditional'} == {
        'ear_tag_id', 'secondary_identifier', 'quantity', 'date_of_birth'}


def animal_column_keys():
    return {w["column-key"] for w in widgets(sections()['livestock_animal_details_section_01']) if "column-key" in w}


def animal_section_schema():
    """The animal section as seeded."""
    return sections()['livestock_animal_details_section_01']


def test_columns_are_the_register_fields_of_the_flat_sections_and_the_one_animal_row():
    columns = set(header())
    assert columns == IDENTITY | PERSONNEL | GEO | ANIMAL
    assert PERSONNEL <= section_widget_ids('livestock_survey_personnel_section_02')
    assert IDENTITY <= set(section_widget_ids('livestock_farmer_lookup'))
    assert ANIMAL <= animal_column_keys()
    full = {**BASE, 'surveyor_name': 'Sample Surveyor', 'surveyor_mobile_number': '0911000000',
            'supervisor_name': 'Sample Supervisor', 'supervisor_mobile_number': '0922000000',
            'region': 'ET04', 'zone': 'ET0404', 'woreda': 'ET040404', 'kebele': 'ET04040404',
            'latitude': '9.01', 'longitude': '38.74', 'secondary_identifier': 'BAND-1', 'quantity': '3',
            'weight': '250.5', 'age': '6 years'}
    assert set(full) == columns
    result = render(full)
    assert set(result) == {'livestock_farmer_lookup', 'ls_survey_personnel', 'ls_livestock_location', 'ls_animal_details'}
    assert not CHILD_SECTIONS & set(result)
    assert set(result['ls_survey_personnel'][0]) == PERSONNEL
    assert set(result['ls_livestock_location'][0]) == {
        'region_id', 'zone_id', 'woreda_id', 'kebele_id', 'geo_lowest_level_value_id', 'geo_code_hierarchy_json',
        'latitude', 'longitude'}
    assert set(result['ls_animal_details'][0]) == ANIMAL
    assert result['ls_animal_details'][0]['quantity'] == 3 and result['ls_animal_details'][0]['weight'] == 250.5


def test_one_row_produces_one_animal_row():
    result = render(BASE)
    assert result['ls_animal_details'] == [{
        'ear_tag_id': 'ET0000000013', 'species': 'CATTLE', 'breed': 'BREED_LOCAL', 'date_of_birth': '2020-01-01',
        'gender': 'SEX_FEMALE', 'health_status': 'HEALTHY', 'vaccination_status': 'UP_TO_DATE',
        'registration_date': '2026-10-29'}]
    assert result['livestock_farmer_lookup'][0]['total_animals'] == 1
    messy = render({**BASE, 'ear_tag_id': ' et 0000000013 ', 'species': ' cattle ', 'gender': 'female',
                    'registration_date': '2026-10-29 00:00:00'})['ls_animal_details']
    assert len(messy) == 1 and messy[0]['ear_tag_id'] == 'ET0000000013' and messy[0]['species'] == 'CATTLE'
    assert messy[0]['gender'] == 'SEX_FEMALE' and messy[0]['registration_date'] == '2026-10-29'


def test_the_rendered_intake_passes_the_finalize_rule_that_refuses_an_intake_without_an_animal():
    required_fields = importlib.import_module(PACKAGE + '.required_fields')
    schema = animal_section_schema()
    messages = required_fields.MESSAGES
    assert required_fields.section_problems(schema, True, [], {}, messages) == ['Livestock details: add at least one row']
    records = render(BASE)['ls_animal_details']
    assert required_fields.section_problems(schema, True, records, {}, messages) == []
    # Vaccination Status is read-only on the form and derived from the vaccination
    # records on approval (vaccination_status_service): a row without it is complete.
    for column in sorted(ANIMAL_REQUIRED - {'vaccination_status'}):
        without = {k: v for k, v in records[0].items() if k != column}
        assert required_fields.section_problems(schema, True, [without], {}, messages), column
    without = {k: v for k, v in records[0].items() if k != 'vaccination_status'}
    assert required_fields.section_problems(schema, True, [without], {}, messages) == []


def test_farmer_lookup_is_a_typed_fan_with_the_animal_count():
    assert render(BASE)['livestock_farmer_lookup'] == [{
        'record_name': 'FR-0000000001', 'farmer_id': 'FR-0000000001', 'fayda_fin': None,
        'fayda_fan_id': '0000123456789012', 'status': 'ACTIVE', 'state': 'DRAFT', 'total_animals': 1}]


def test_typed_fin_and_header_case_and_spacing():
    result = render({**ANIMAL_ROW, 'Farmer_ID': ' fr-0000000001 ', 'FAYDA_ID': '123456789012', 'Surveyor_Name': ' Sample '})
    lookup = result['livestock_farmer_lookup'][0]
    assert (lookup['farmer_id'], lookup['fayda_fin'], lookup['fayda_fan_id']) == ('FR-0000000001', '123456789012', None)
    assert result['ls_survey_personnel'] == [{'surveyor_name': 'Sample'}]


def test_identity_location_and_personnel_match_what_the_odk_template_renders_for_the_same_holding():
    identity = {'farmer_id': 'FR-0000000001', 'fayda_id': '0000123456789012'}
    odk = render({'farmer': identity,
                  'location': {'location_source': 'mds', 'region_code': 'ET04', 'zone_code': 'ET0404',
                               'woreda_code': 'ET040404', 'kebele_code': 'ET04040404'},
                  'survey_personnel': {'surveyor_name': 'Sample', 'surveyor_mobile_number': '1',
                                       'supervisor_name': 'Chief', 'supervisor_mobile_number': '2'},
                  'livestock': [{'species_id': 'cattle', 'breed': 'local', 'gender': 'female', 'ear_tag_id': 'ET0000000013',
                                 'date_of_birth': '2020-01-01', 'registration_date': '2026-10-29',
                                 'health_status': 'healthy', 'vaccination_status': 'up_to_date'}]}, 'odk_to_livestock_intake.j2')
    actual = render({**BASE, 'surveyor_name': 'Sample', 'surveyor_mobile_number': '1', 'supervisor_name': 'Chief',
                     'supervisor_mobile_number': '2', 'region': 'ET04', 'zone': 'ET0404', 'woreda': 'ET040404',
                     'kebele': 'ET04040404'})
    for key in ('farmer_id', 'fayda_fin', 'fayda_fan_id', 'record_name', 'status', 'state', 'total_animals'):
        assert actual['livestock_farmer_lookup'][0][key] == odk['livestock_farmer_lookup'][0][key], key
    assert actual['ls_survey_personnel'] == odk['ls_survey_personnel']
    for key, value in actual['ls_livestock_location'][0].items():
        assert odk['ls_livestock_location'][0][key] == value, key


def test_location_stops_at_the_deepest_level_given_and_numbers_become_numbers():
    location = render({**BASE, 'region': 'et04', 'zone': 'ET0404', 'latitude': '-9.5', 'longitude': '38'})['ls_livestock_location'][0]
    assert location['geo_lowest_level_value_id'] == 'ET0404'
    assert [h['level_value_id'] for h in location['geo_code_hierarchy_json']['hierarchy']] == ['ET04', 'ET0404']
    assert 'woreda_id' not in location and location['latitude'] == -9.5 and location['longitude'] == 38.0


def test_gen1_location_codes_are_kept_as_given():
    # openg2p-data #97: Gen1 codes do not nest and some kebele ids are lower case.
    location = render({**BASE, 'region': ' et03 ', 'zone': 'ET0311', 'woreda': '31512',
                       'kebele': '03113151299_pula_new'})['ls_livestock_location'][0]
    assert [h['level_value_id'] for h in location['geo_code_hierarchy_json']['hierarchy']] == [
        'ET03', 'ET0311', '31512', '03113151299_pula_new']
    assert location['kebele_id'] == location['geo_lowest_level_value_id'] == '03113151299_pula_new'


DATE = 'must be a date as YYYY-MM-DD, for example 2026-10-29'


@pytest.mark.parametrize('undefined', ENVIRONMENTS)
@pytest.mark.parametrize('change,message', [
    ({'fayda_id': '12345'}, 'Fayda ID must be a 16-digit FAN or a 12-digit FIN, or empty'),
    ({'species': ''}, 'Species is required'),
    ({'breed': ''}, 'Breed is required'),
    ({'gender': ''}, 'Gender is required'),
    ({'gender': 'OTHER'}, 'Gender: choose one of SEX_MALE, SEX_FEMALE, SEX_MIXED'),
    ({'gender': 'SEX_MALE_NEUTER'}, 'Gender: choose one of SEX_MALE, SEX_FEMALE, SEX_MIXED'),
    ({'health_status': ''}, 'Health status is required'),
    ({'health_status': 'well'}, 'Health status: choose one of HEALTHY, SICK, QUARANTINED, DECEASED'),
    ({'vaccination_status': ''}, 'Vaccination status is required'),
    ({'registration_date': ''}, 'Registration date is required'),
    ({'registration_date': '29/10/2026'}, f'Registration date {DATE}'),
    ({'date_of_birth': 'last year'}, f'Date of birth {DATE}'),
    ({'weight': 'heavy'}, 'Weight must be a number, not "heavy"'),
    ({'quantity': 'many'}, 'Quantity must be a number, not "many"'),
    ({'latitude': 'north', 'longitude': '38'}, 'Latitude must be a number, not "north"'),
    ({'latitude': '91', 'longitude': '38'}, 'Latitude must be between -90 and 90'),
    ({'latitude': '9', 'longitude': '181'}, 'Longitude must be between -180 and 180'),
    ({'latitude': '9'}, 'Latitude and longitude must be given together'),
    ({'zone': 'ET0404'}, 'Zone needs the region as well'),
    ({'region': 'ET04', 'woreda': 'ET040404'}, 'Woreda needs the zone as well'),
    ({'kebele': 'ET04040404'}, 'Kebele needs the woreda as well'),
])
def test_a_value_the_register_cannot_take_fails_the_row_with_a_plain_sentence(change, message, undefined):
    with pytest.raises(UndefinedError) as refused:
        render({**BASE, **change}, undefined=undefined)
    assert str(refused.value) == message


FARMER_ID_MESSAGE = 'Farmer ID must be FR- plus 10 digits'


@pytest.mark.parametrize('undefined', ENVIRONMENTS)
def test_a_farmer_id_of_10_digits_passes(undefined):
    assert render(BASE, undefined=undefined)['livestock_farmer_lookup'][0]['farmer_id'] == 'FR-0000000001'


@pytest.mark.parametrize('undefined', ENVIRONMENTS)
@pytest.mark.parametrize('farmer_id', ['FR-123456789012', 'FR-123456789', 'FR-1', ''])
def test_a_farmer_id_that_is_not_10_digits_fails_with_the_readable_message(farmer_id, undefined):
    with pytest.raises(UndefinedError) as refused:
        render({**BASE, 'farmer_id': farmer_id}, undefined=undefined)
    assert str(refused.value) == FARMER_ID_MESSAGE


@pytest.mark.parametrize('undefined', ENVIRONMENTS)
def test_a_row_without_a_farmer_id_column_is_still_refused(undefined):
    row = {key: value for key, value in BASE.items() if key != 'farmer_id'}
    with pytest.raises(UndefinedError, match=FARMER_ID_MESSAGE):
        render(row, undefined=undefined)


@pytest.mark.parametrize('fayda_id', ['', '   '])
def test_a_row_without_a_fayda_id_imports_by_farmer_id(fayda_id):
    lookup = render({**BASE, 'fayda_id': fayda_id})['livestock_farmer_lookup'][0]
    assert (lookup['farmer_id'], lookup['fayda_fin'], lookup['fayda_fan_id']) == ('FR-0000000001', None, None)


@pytest.mark.parametrize('value, code', [('MALE', 'SEX_MALE'), ('mixed', 'SEX_MIXED'), ('SEX_FEMALE', 'SEX_FEMALE'),
                                         (' sex_female ', 'SEX_FEMALE')])
def test_gender_is_a_master_data_code_and_the_earlier_template_codes_still_read(value, code):
    assert render({**BASE, 'gender': value})['ls_animal_details'][0]['gender'] == code


def test_import_batch_code_is_gone_from_the_extension():
    models = importlib.import_module(PACKAGE + '.register_domain.models')
    services = importlib.import_module(PACKAGE + '.register_domain.services')
    app = (ROOT / 'app.py').read_text(encoding='utf-8')
    for name in ('G2PRegisterImportBatch', 'G2PRegisterHistoryImportBatch', 'G2PIntakeFormImportBatch',
                 'ImportSourceSystemEnum', 'ImportStateEnum'):
        assert not hasattr(models, name), name
        assert name not in app
    assert not hasattr(services, 'G2PRegisterDomainServiceImportBatch')
    assert 'ImportBatch' not in app
    for relative in ('register_domain/models/import_batch.py', 'register_domain/schemas/import_batch.py',
                     'register_domain/services/g2p_register_domain_service_import_batch.py'):
        assert not (ROOT / relative).exists(), relative
    assert 'importbatch' not in (ROOT / 'register_domain/id_generator/g2p_id_generator_service.py').read_text(encoding='utf-8')


def test_import_batch_register_is_not_seeded():
    seeded = ''.join(p.read_text(encoding='utf-8') for p in META.rglob('*.sql'))
    for retired in (RETIRED_REGISTER, 'livestock_import_batch_details_section_01', 'ls_import_batch_details'):
        assert retired not in seeded, retired
    assert 'livestock_import_batch_tab' not in {r['tab_label'] for r in rows('g2p_register_ui_tabs')}
