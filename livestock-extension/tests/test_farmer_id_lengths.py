"""A Farmer ID is FR- followed by exactly 10 digits. Nothing else passes: not 9, 11 or 12 digits, not other
prefixes or digit scripts. The Fayda FIN stays exactly 12 digits."""
import importlib
import importlib.util
import json
import os
import re
from pathlib import Path

import jinja2
import jinja2.exceptions
import pytest
from seed_rows import sections, widgets
from jinja2 import Environment

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
pytestmark = pytest.mark.skipif("livestock" not in PACKAGE, reason="livestock extension")
ROOT = Path(importlib.import_module(PACKAGE).__file__).parent
REPO = ROOT.parents[2]

ACCEPTED = ["FR-0000000001", "FR-1234567890", "FR-3456789012"]
ARABIC = "".join(chr(0x661 + i) for i in range(9))  # Arabic-Indic digits: not ASCII digits
REFUSED = ["FR-123456789012", "FR-", "FR-1", "FR-000000001", "FR-00000000001", "FR-0000000000001", "FR-00000000000001",
           "FR-000000000A", "FR-12345 67890", "FR--123456789", "FR-" + ARABIC + chr(0x660),
           "FR-" + chr(0x661) * 12, "0000000001", "FR-0000000001x", "XR-0000000001", "FR-0000000001\n"]


def text(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def compiled_pattern(source):
    match = re.search(r'FARMER_ID_PATTERN = re\.compile\(r"([^"]+)"\)', source)
    assert match, "identifier_rules no longer defines FARMER_ID_PATTERN"
    return re.compile(match.group(1))


@pytest.mark.parametrize("service", ["g2p_register_domain_service_farmer.py",
                                     "g2p_register_domain_service_livestock.py"])
def test_domain_service_pattern_takes_exactly_ten_digits(service):
    # G2R-663: both services check through the one shared validator, whose pattern lives in identifier_rules.
    assert "validate_farmer_id(record)" in text("register_domain", "services", service)
    source = text("register_domain", "services", "identifier_rules.py")
    pattern = compiled_pattern(source)
    # The shared check strips, upper-cases and then requires a full match.
    assert "FARMER_ID_PATTERN.fullmatch(str(value).strip().upper())" in source
    for value in ACCEPTED:
        assert pattern.fullmatch(value.strip().upper()), value
    for value in REFUSED:
        assert not pattern.fullmatch(value.strip().upper()) or value.strip() in ACCEPTED, repr(value)


@pytest.mark.parametrize("module_name,cls", [
    ("g2p_register_domain_service_farmer", "G2PRegisterDomainServiceFarmer"),
    ("g2p_register_domain_service_livestock", "G2PRegisterDomainServiceLivestock"),
])
def test_domain_service_validation_end_to_end_when_the_platform_is_installed(module_name, cls):
    pytest.importorskip("openg2p_registry_core")
    module = importlib.import_module(PACKAGE + ".register_domain.services." + module_name)
    service = object.__new__(getattr(module, cls))
    for value in ACCEPTED:
        service._validate_farmer_id({"farmer_id": value})
    for value in REFUSED:
        if value.strip() in ACCEPTED:
            continue  # surrounding whitespace is trimmed before the check, as before
        with pytest.raises(Exception) as refused:
            service._validate_farmer_id({"farmer_id": value})
        assert "exactly 10 digits" in str(refused.value)


def load_profile():
    spec = importlib.util.spec_from_file_location("g2p_661_profile", ROOT / "farmer_reference" / "profile.py")
    profile = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(profile)
    return profile


def test_normalize_farmer_id_keeps_the_original_text():
    profile = load_profile()
    for value in ACCEPTED:
        assert profile.normalize_farmer_id(value) == value
    for value in REFUSED + ["fr-0000000001", "fr-000000000001"]:
        if value.strip() in ACCEPTED:
            continue
        with pytest.raises(profile.FarmerReferenceError):
            profile.normalize_farmer_id(value)


def test_fayda_identities_keep_their_lengths():
    profile = load_profile()
    assert profile.normalize_fin("123456789012") == "123456789012"
    with pytest.raises(profile.FarmerReferenceError):
        profile.normalize_fin("1234567890")
    assert profile.normalize_uid("1234567890123456") == "1234567890123456"
    with pytest.raises(profile.FarmerReferenceError):
        profile.normalize_uid("1234567890")


def test_seed_validation_patterns_take_ten_digits_only():
    patterns = [w["widget-data-validation"]["pattern"] for schema in sections().values() for w in widgets(schema)
                if (w.get("widget-data-validation") or {}).get("pattern", "").startswith("^\\s*FR-")]
    assert patterns
    for raw in patterns:
        pattern = re.compile(raw)
        for value in ACCEPTED + [" FR-0000000001 "]:
            assert pattern.search(value), (raw, value)
        for value in REFUSED:
            if value.endswith("\n"):
                continue
            assert not pattern.search(value), (raw, repr(value))


def test_no_seed_or_message_still_promises_only_twelve_digits_for_the_farmer_id():
    for path in ROOT.rglob("*"):
        if path.suffix in {".py", ".sql", ".j2"} and path.is_file():
            body = path.read_text(encoding="utf-8")
            assert not re.search(r"FR-\s+followed by (?:exactly )?12 digits", body), path


def render(farmer_id, fayda_id="0000 1234 5678 9012"):
    template = (ROOT / "templates" / "livestock_file_import_intake.j2").read_text(encoding="utf-8")
    row = {"farmer_id": farmer_id, "fayda_id": fayda_id, "species": "CATTLE", "breed": "BREED_LOCAL",
           "gender": "FEMALE", "health_status": "HEALTHY", "vaccination_status": "UP_TO_DATE",
           "registration_date": "2026-10-29", "date_of_birth": "2020-01-01", "ear_tag_id": "ET0000000013"}
    return json.loads(Environment().from_string(template).render(expanded=row))


@pytest.mark.parametrize("farmer_id", ACCEPTED)
def test_file_import_keeps_the_farmer_id_as_typed(farmer_id):
    assert render(farmer_id)["livestock_farmer_lookup"][0]["farmer_id"] == farmer_id


@pytest.mark.parametrize("farmer_id", [v for v in REFUSED if v == v.strip() and v])
def test_file_import_refuses_other_lengths(farmer_id):
    with pytest.raises(Exception):
        render(farmer_id)


def test_file_import_fayda_ids_keep_their_lengths():
    assert render("FR-0000000001", "123456789012")["livestock_farmer_lookup"][0]["fayda_fin"] == "123456789012"
    with pytest.raises(Exception):
        render("FR-0000000001", "1234567890")


INBOUND = {
    "odk_to_livestock_intake.j2": lambda farmer_id: {"farmer": {"farmer_id": farmer_id}},
    "dci_to_openg2p_livestock.json.j2": lambda farmer_id: {"livestock_details": {"farmer_info": {"farmer_id": farmer_id}}},
}
READABLE = "Farmer ID must be FR- plus 10 digits"


def render_inbound(template, farmer_id, undefined):
    from jinja2 import Environment as Env
    source = (ROOT / "templates" / template).read_text(encoding="utf-8")
    return json.loads(Env(undefined=undefined).from_string(source).render(expanded=INBOUND[template](farmer_id)))


@pytest.mark.parametrize("undefined", [jinja2.Undefined, jinja2.ChainableUndefined])
@pytest.mark.parametrize("template", sorted(INBOUND))
def test_inbound_templates_take_a_ten_digit_farmer_id_and_a_missing_one(template, undefined):
    assert render_inbound(template, "FR-0000000001", undefined)
    assert render_inbound(template, "", undefined)


@pytest.mark.parametrize("undefined", [jinja2.Undefined, jinja2.ChainableUndefined])
@pytest.mark.parametrize("farmer_id", ["FR-123456789012", "FR-123456789"])
@pytest.mark.parametrize("template", sorted(INBOUND))
def test_inbound_templates_refuse_other_lengths_with_the_readable_message(template, farmer_id, undefined):
    with pytest.raises(jinja2.exceptions.UndefinedError) as refused:
        render_inbound(template, farmer_id, undefined)
    assert str(refused.value) == READABLE
