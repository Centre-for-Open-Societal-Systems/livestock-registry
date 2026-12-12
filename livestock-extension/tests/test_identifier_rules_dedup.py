"""G2R-663: the Farmer ID, mobile number and ear tag formats live in one place, and every path keeps
the behaviour it had when each service carried its own copy.

The LEGACY_* values below are the checks exactly as the services wrote them before the move. Each shared
check is compared with its legacy twin over one corpus, so a change in what is accepted, in what is
stored, or in the wording of a message fails here. The corpus covers lower-case and mixed-case prefixes,
non-ASCII digits, and every kind of padding (including a trailing newline, which `$` tolerates)."""
import importlib
import importlib.util
import os
import re
from pathlib import Path

import pytest

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
pytestmark = pytest.mark.skipif("livestock" not in PACKAGE, reason="livestock extension")
ROOT = Path(importlib.import_module(PACKAGE).__file__).parent
SERVICES = ROOT / "register_domain" / "services"

# ---- the checks as they were, frozen -----------------------------------------------------------------
LEGACY_FARMER_ID = re.compile(r"FR-(?:[0-9]{10}|[0-9]{12})")
LEGACY_MOBILE = re.compile(r"^(\+251[79]\d{8}|0[79]\d{8})$")
LEGACY_EAR_TAG = re.compile(r"^ET\d{10}$")                       # animal and retagging services
LEGACY_EAR_TAG_NUMBER = re.compile(r"^ET(\d{10})$")              # vital event service
LEGACY_EAR_TAG_ANY_CASE = re.compile(r"^ET\d{10}$", re.IGNORECASE)  # normalize_ear_tag_text
LEGACY_FARMER_ID_MESSAGE = (
    "Farmer ID: enter FR- followed by exactly 10 digits (or, for older IDs, exactly 12 digits), for example FR-1234567890"
)
ARABIC_ZERO, ARABIC_ONE = chr(0x660), chr(0x661)


def legacy_farmer_id(value):
    return bool(LEGACY_FARMER_ID.fullmatch(str(value).strip().upper()))


def legacy_mobile(value):
    return bool(LEGACY_MOBILE.match(str(value).strip()))


def legacy_animal_ear_tag(value):          # g2p_register_domain_service_animal._validate_ear_tag_id
    normalized = re.sub(r"\s+", "", str(value)).upper()
    return bool(LEGACY_EAR_TAG.match(normalized)), normalized


def legacy_normalize_ear_tag_text(value):  # domain_validation_utils.normalize_ear_tag_text
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    compact = re.sub(r"\s+", "", str(value))
    if LEGACY_EAR_TAG_ANY_CASE.match(compact):
        return compact.upper()
    return str(value).strip()


def legacy_retag_new_tag(value):           # g2p_register_domain_service_retagging
    tag = legacy_normalize_ear_tag_text(value) or ""
    return bool(LEGACY_EAR_TAG.match(tag)), tag


def legacy_vital_number(tag):              # g2p_register_domain_service_vital_event
    match = LEGACY_EAR_TAG_NUMBER.match((tag or "").strip().upper())
    return int(match.group(1)) if match else None


# ---- the corpus --------------------------------------------------------------------------------------
PADDING = ["", " ", "  ", "\t", "\n", "\r\n", " ", " "]
FARMER_IDS = ["FR-1234567890", "FR-123456789012", "fr-1234567890", "Fr-1234567890", "fR-123456789012",
              "fr-123456789012", "FR-123456789", "FR-12345678901", "FR-" + ARABIC_ZERO * 10,
              "FR-" + ARABIC_ONE * 12, "FR-1234 567890", "FR--123456789", "XR-1234567890", "1234567890",
              "FR-1234567890x", "ſr-1234567890", "FR‐1234567890", ""]
MOBILES = ["+251911223344", "+251711223344", "0911223344", "0711223344", "+251811223344", "911223344",
           "+2519112233445", "+251" + ARABIC_ZERO * 9, "0" + "9" + ARABIC_ZERO * 8, "+251 911223344",
           "0911 223344", "+25191122334", "00911223344", ""]
EAR_TAGS = ["ET1234567890", "et1234567890", "Et1234567890", "eT1234567890", "ET123456789", "ET12345678901",
            "ET" + ARABIC_ZERO * 10, "ET" + ARABIC_ONE * 10, "ET 1234567890", "E T1234567890",
            "ET-1234567890", "ETx234567890", "1234567890", "ſt1234567890", "ıt1234567890",
            "ET1234567890\n", "FLOCK-7", "hive 12", ""]


def corpus(bodies):
    return [pad_in + body + pad_out for body in bodies for pad_in in PADDING for pad_out in PADDING]


def load_rules():
    path = SERVICES / "identifier_rules.py"
    assert path.is_file(), "identifier_rules.py is the one home of the shared formats"
    spec = importlib.util.spec_from_file_location("g2p_663_identifier_rules", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- one home -----------------------------------------------------------------------------------------
@pytest.mark.parametrize("name", ["g2p_register_domain_service_farmer.py", "g2p_register_domain_service_livestock.py",
                                  "g2p_register_domain_service_animal.py", "g2p_register_domain_service_retagging.py",
                                  "g2p_register_domain_service_vital_event.py", "domain_validation_utils.py"])
def test_no_service_defines_its_own_copy_of_a_shared_format(name):
    source = (SERVICES / name).read_text(encoding="utf-8")
    for old in ("_FARMER_ID_PATTERN", "_MOBILE_NUMBER_PATTERN", "_EAR_TAG_PATTERN", "_NATIONAL_EAR_TAG"):
        assert not re.search(rf"^{old} = re\.compile", source, re.M), f"{name} still defines {old}"


def test_each_format_is_written_once_in_the_services():
    seen = {}
    for path in SERVICES.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for needle in (r"FR-(?:[0-9]{10}|[0-9]{12})", r"(\+251[79]\d{8}|0[79]\d{8})", r"^ET(\d{10})$", r"^ET\d{10}$"):
            if needle in text:
                seen.setdefault(needle, []).append(path.name)
    for needle, files in seen.items():
        assert files == ["identifier_rules.py"], (needle, files)


# ---- the shared patterns are the legacy patterns ------------------------------------------------------
def test_shared_patterns_keep_their_text_and_flags():
    rules = load_rules()
    assert rules.FARMER_ID_PATTERN.pattern == LEGACY_FARMER_ID.pattern and rules.FARMER_ID_PATTERN.flags == LEGACY_FARMER_ID.flags
    assert rules.MOBILE_NUMBER_PATTERN.pattern == LEGACY_MOBILE.pattern and rules.MOBILE_NUMBER_PATTERN.flags == LEGACY_MOBILE.flags
    assert rules.EAR_TAG_PATTERN.pattern == LEGACY_EAR_TAG_NUMBER.pattern and rules.EAR_TAG_PATTERN.flags == LEGACY_EAR_TAG_NUMBER.flags
    # the any-case form normalize_ear_tag_text used is the same text with IGNORECASE and nothing else
    assert rules.EAR_TAG_ANY_CASE_PATTERN.pattern == LEGACY_EAR_TAG_NUMBER.pattern
    assert rules.EAR_TAG_ANY_CASE_PATTERN.flags == LEGACY_EAR_TAG_ANY_CASE.flags


# ---- differential: same answers as before, input by input ---------------------------------------------
def test_farmer_id_check_matches_the_legacy_check_on_every_input():
    rules = load_rules()
    for value in corpus(FARMER_IDS):
        assert rules.is_farmer_id(value) == legacy_farmer_id(value), repr(value)


def test_a_lower_case_farmer_id_prefix_is_still_accepted_and_still_stored_as_typed():
    rules = load_rules()
    for value in ("fr-1234567890", "fr-123456789012", " Fr-1234567890 "):
        assert rules.is_farmer_id(value), value
    assert rules.FARMER_ID_PATTERN.fullmatch("fr-1234567890") is None   # the pattern itself is case-sensitive


def test_the_strict_reference_normalizer_stays_separate_and_refuses_a_lower_case_prefix():
    spec = importlib.util.spec_from_file_location("g2p_663_profile", ROOT / "farmer_reference" / "profile.py")
    profile = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(profile)
    assert profile.normalize_farmer_id("FR-1234567890") == "FR-1234567890"
    for value in ("fr-1234567890", "fr-123456789012"):
        with pytest.raises(profile.FarmerReferenceError):
            profile.normalize_farmer_id(value)


def test_mobile_check_matches_the_legacy_check_on_every_input():
    rules = load_rules()
    for value in corpus(MOBILES):
        assert rules.is_mobile_number(value) == legacy_mobile(value), repr(value)


def test_ear_tag_paths_match_their_legacy_twins_on_every_input():
    rules = load_rules()
    for value in corpus(EAR_TAGS):
        normalized = re.sub(r"\s+", "", str(value)).upper()           # animal service, unchanged call-site step
        assert (bool(rules.EAR_TAG_PATTERN.match(normalized)), normalized) == legacy_animal_ear_tag(value), repr(value)
        compact = re.sub(r"\s+", "", str(value))                       # normalize_ear_tag_text, unchanged step
        text = compact.upper() if rules.EAR_TAG_ANY_CASE_PATTERN.match(compact) else str(value).strip()
        if value is None or not str(value).strip():
            text = None
        assert text == legacy_normalize_ear_tag_text(value), repr(value)
        tag = legacy_normalize_ear_tag_text(value) or ""              # retagging service
        assert (bool(rules.EAR_TAG_PATTERN.match(tag)), tag) == legacy_retag_new_tag(value), repr(value)
        match = rules.EAR_TAG_PATTERN.match((value or "").strip().upper())   # vital event service
        assert (int(match.group(1)) if match else None) == legacy_vital_number(value), repr(value)


def test_a_lower_case_ear_tag_prefix_is_still_upper_cased_where_it_was():
    rules = load_rules()
    for value in ("et1000000001", " et1000000001 ", "Et1000000001"):
        assert re.sub(r"\s+", "", value).upper() == "ET1000000001"
        assert rules.EAR_TAG_ANY_CASE_PATTERN.match(re.sub(r"\s+", "", value))
        assert not rules.EAR_TAG_PATTERN.match(value.strip())          # the exact pattern stays case-sensitive


# ---- messages and record handling, when the platform is installed -------------------------------------
@pytest.mark.parametrize("module_name,cls", [
    ("g2p_register_domain_service_farmer", "G2PRegisterDomainServiceFarmer"),
    ("g2p_register_domain_service_livestock", "G2PRegisterDomainServiceLivestock"),
])
def test_service_validators_keep_their_messages_and_leave_the_record_alone(module_name, cls):
    pytest.importorskip("openg2p_registry_core")
    module = importlib.import_module(PACKAGE + ".register_domain.services." + module_name)
    service = object.__new__(getattr(module, cls))
    for value in ("FR-1234567890", "fr-1234567890", " fr-123456789012 ", None, "", "  "):
        record = {"farmer_id": value}
        service._validate_farmer_id(record)
        assert record == {"farmer_id": value}
    for value in ("FR-12345", "fr-", "FR-1234567890x"):
        with pytest.raises(Exception) as refused:
            service._validate_farmer_id({"farmer_id": value})
        assert LEGACY_FARMER_ID_MESSAGE in str(refused.value)
    for field in ("surveyor_mobile_number", "supervisor_mobile_number"):
        service._validate_mobile_number({field: "0911223344"}, field)
        service._validate_mobile_number({field: ""}, field)
        with pytest.raises(Exception) as refused:
            service._validate_mobile_number({field: "912148121"}, field)
        label = field.replace("_", " ").title()
        assert f"{label}: enter an Ethiopian mobile number, for example +251911223344 or 0911223344" in str(refused.value)
