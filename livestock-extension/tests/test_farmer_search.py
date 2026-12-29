"""The Farmer enricher's signed, consented search and the checks on the answer, with synthetic keys."""

import importlib
import json
import os
from datetime import UTC, datetime, timedelta

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
search = importlib.import_module(PACKAGE + ".ingestion_pipeline.enricher_services.g2p_livestock_enricher_services")
FAN = "0012345678901234"
FARMER = "FR-0000000001"
NOW = datetime.now(UTC)
P = "REGISTRY_FARMER_REFERENCE_"


@pytest.fixture(scope="module")
def keys():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return (key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode(),
            key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode())


@pytest.fixture(autouse=True)
def configured(keys, tmp_path, monkeypatch):
    (tmp_path / "private.pem").write_text(keys[0])
    (tmp_path / "public.pem").write_text(keys[1])
    for name, value in {"DCI_URL": "https://synthetic-source.invalid/search", "SENDER_ID": "synthetic-receiver",
                        "SOURCE_ID": "synthetic-source", "SIGNING_KID": "synthetic-caller",
                        "SOURCE_KID": "synthetic-source-key", "CONSENT_AUDIENCE": "synthetic-consent",
                        "CONSENT_CONTROLLER": "synthetic-controller", "CONSENT_PURPOSE": "synthetic-purpose",
                        "CONSENT_SCOPES": "farmer_personal_details, farmer_reference",
                        "SIGNING_KEY_FILE": str(tmp_path / "private.pem"),
                        "SOURCE_PUBLIC_KEY_FILE": str(tmp_path / "public.pem")}.items():
        monkeypatch.setenv(P + name, value)
    return keys


def resign(body, kid="synthetic-source-key"):
    unsigned = {"header": body["header"], "message": body["message"]}
    with pytest.MonkeyPatch.context() as patched:
        patched.setenv(P + "SIGNING_KID", kid)
        body["signature"] = search.sign(search.canonical(unsigned))
    return body


def signed(request, records=None, **changes):
    block = {"source_record_id": "synthetic-person", "farmer_id": FARMER, "fin": None, "fan": FAN,
             "record_status": "ACTIVE", "approved_at": (NOW - timedelta(seconds=10)).isoformat(),
             "first_name": "Abebe"}
    block.update(changes)
    body = {
        "header": {"version": "1.0.0", "message_ts": NOW.isoformat(), "status": "succ",
                   "sender_id": request["header"]["receiver_id"], "receiver_id": request["header"]["sender_id"],
                   "action": "search", "message_id": request["header"]["message_id"],
                   "meta": {"signature_validation": "enabled", "consent_enforcement": "enabled"}},
        "message": {"transaction_id": request["message"]["transaction_id"], "search_response": [{
            "status": "succ", "reference_id": request["message"]["search_request"][0]["reference_id"],
            "data": {"reg_records": [{"farmer_reference": block}] if records is None else records}}]},
    }
    return resign(body)


@pytest.fixture
def farmer_registry(monkeypatch):
    """Answers the search; ``reply`` turns the request into the answer."""
    sent = []
    state = {"reply": signed}

    def handle(request):
        sent.append(json.loads(request.content))
        reply = state["reply"](sent[-1])
        return reply if isinstance(reply, httpx.Response) else httpx.Response(200, json=reply)

    real = httpx.Client
    monkeypatch.setattr(search.httpx, "Client",
                        lambda **kwargs: real(transport=httpx.MockTransport(handle), **kwargs))
    state["sent"] = sent
    return state


def criteria(request):
    return request["message"]["search_request"][0]["search_criteria"]


@pytest.mark.parametrize("farmer_id,fan,field,subject", [
    (FARMER, None, "functional_record_id", {"type": "farmer_id", "value": FARMER}),
    (None, FAN, "foundational_id", {"type": "fayda_fan_id", "value": FAN}),
])
def test_the_query_and_consent_name_one_approved_farmer(configured, farmer_id, fan, field, subject):
    request = search.build_request(farmer_id, fan)
    query = criteria(request)["query"]["value"]["expression"]["query"]
    assert query == {field: {"$eq": subject["value"]}, "record_status": {"$in": ["ACTIVE", "INACTIVE"]}}
    consent = jwt.decode(criteria(request)["authorize"]["consent_jws"], configured[1], algorithms=["RS256"],
                         audience="synthetic-consent")
    assert consent["subject_id"] == subject
    assert consent["data_scopes"] == ["farmer_personal_details", "farmer_reference"]
    assert request["signature"].split(".")[1] == ""


def test_a_message_with_only_the_farmer_id_gets_the_details(farmer_registry):
    enriched = search.G2PFarmerEnricherService().enrich({"farmer_id": FARMER, "event_id": "e1"}, None)
    assert enriched["farmer_id"] == FARMER and enriched["event_id"] == "e1"
    assert enriched["farmer_reference"]["first_name"] == "Abebe"
    assert len(farmer_registry["sent"]) == 1


def test_a_message_that_carries_the_details_is_not_searched(farmer_registry):
    message = {"farmer_id": FARMER, "farmer_reference": {"farmer_id": FARMER}}
    assert search.G2PFarmerEnricherService().enrich(message, None) == message
    assert farmer_registry["sent"] == []


def test_the_sample_loader_finds_the_farmer_id_by_fan(farmer_registry):
    assert search.search_farmer(fan=FAN)["farmer_id"] == FARMER


@pytest.mark.parametrize("farmer_id", ["", "FR-1", "fr-0000000001", None])
def test_a_malformed_farmer_id_is_never_searched(farmer_registry, farmer_id):
    with pytest.raises(search.FarmerSearchError, match="exactly 10 digits"):
        search.G2PFarmerEnricherService().enrich({"farmer_id": farmer_id}, None)
    assert farmer_registry["sent"] == []


def test_an_unknown_or_inactive_farmer_is_absent_and_says_so(farmer_registry):
    farmer_registry["reply"] = lambda request: signed(request, records=[])
    with pytest.raises(search.FarmerSearchError, match="No approved farmer with this Farmer ID") as error:
        search.search_farmer(FARMER)
    assert error.value.absent and FARMER not in str(error.value)
    farmer_registry["reply"] = lambda request: signed(request, record_status="ARCHIVED")
    with pytest.raises(search.FarmerSearchError, match="is not approved") as error:
        search.search_farmer(FARMER)
    assert error.value.absent


def test_an_inactive_farmer_is_answered_as_inactive(farmer_registry):
    farmer_registry["reply"] = lambda request: signed(request, record_status="INACTIVE")
    assert search.search_farmer(FARMER)["record_status"] == "INACTIVE"


@pytest.mark.parametrize("source_id", [None, "", "  ", 7, ["x"], "x" * 201])
def test_a_farmer_without_a_text_source_record_id_is_not_approved(farmer_registry, source_id):
    farmer_registry["reply"] = lambda request: signed(request, source_record_id=source_id)
    with pytest.raises(search.FarmerSearchError, match="is not approved"):
        search.search_farmer(FARMER)


@pytest.mark.parametrize("changes", [{"farmer_id": "FR-9999999999"}, {"farmer_id": "FR-1"}])
def test_a_signed_answer_cannot_name_another_farmer(farmer_registry, changes):
    farmer_registry["reply"] = lambda request: signed(request, **changes)
    with pytest.raises(search.FarmerSearchError, match="another farmer"):
        search.search_farmer(FARMER)


def test_a_signed_answer_cannot_name_another_fan(farmer_registry):
    farmer_registry["reply"] = lambda request: signed(request, fan="0099999999999999")
    with pytest.raises(search.FarmerSearchError, match="another farmer") as error:
        search.search_farmer(fan=FAN)
    assert FAN not in str(error.value)


def tampered(request):
    body = signed(request)
    body["message"]["search_response"][0]["data"]["reg_records"][0]["farmer_reference"]["first_name"] = "Other"
    return body


def other_key(request):
    return resign(signed(request), kid="someone-else")


@pytest.mark.parametrize("reply", [tampered, other_key])
def test_an_answer_the_farmer_registry_did_not_sign_is_refused(farmer_registry, reply):
    farmer_registry["reply"] = reply
    with pytest.raises(search.FarmerSearchError, match="not signed by the Farmer Registry"):
        search.search_farmer(FARMER)


@pytest.mark.parametrize("name,change", [
    ("consent_enforcement", lambda h: h["meta"].update(consent_enforcement="disabled")),
    ("signature_validation", lambda h: h["meta"].update(signature_validation="disabled")),
    ("message_id", lambda h: h.update(message_id="another")),
    ("sender_id", lambda h: h.update(sender_id="another")),
    ("status", lambda h: h.update(status="rjct")),
])
def test_a_signed_answer_without_consent_checks_or_to_another_search_is_refused(farmer_registry, name, change):
    def reply(request):
        body = signed(request)
        change(body["header"])
        return resign(body)

    farmer_registry["reply"] = reply
    with pytest.raises(search.FarmerSearchError, match=name):
        search.search_farmer(FARMER)


def test_an_old_answer_is_refused(farmer_registry):
    def reply(request):
        body = signed(request)
        body["header"]["message_ts"] = (NOW - timedelta(hours=1)).isoformat()
        return resign(body)

    farmer_registry["reply"] = reply
    with pytest.raises(search.FarmerSearchError, match="out of date"):
        search.search_farmer(FARMER)


@pytest.mark.parametrize("reply", [httpx.Response(503), httpx.Response(302, headers={"location": "https://x.invalid"}),
                                   httpx.Response(200, content=b"not json")])
def test_an_unreachable_or_redirecting_farmer_registry_is_not_absence(farmer_registry, reply):
    farmer_registry["reply"] = lambda request: reply
    with pytest.raises(search.FarmerSearchError, match="could not be searched") as error:
        search.search_farmer(FARMER)
    assert not error.value.absent and len(farmer_registry["sent"]) == 1


def test_an_oversized_answer_is_refused(farmer_registry):
    farmer_registry["reply"] = lambda request: httpx.Response(200, content=b" " * (search.MAX_RESPONSE_BYTES + 1))
    with pytest.raises(search.FarmerSearchError, match="too large"):
        search.search_farmer(FARMER)


@pytest.mark.parametrize("missing", ["DCI_URL", "SIGNING_KEY_FILE", "SOURCE_PUBLIC_KEY_FILE", "CONSENT_SCOPES"])
def test_a_missing_setting_refuses_the_search_and_names_it(farmer_registry, monkeypatch, missing):
    monkeypatch.delenv(P + missing)
    with pytest.raises(search.FarmerSearchError, match=P + missing):
        search.search_farmer(FARMER)


def test_an_unsafe_signature_algorithm_is_refused(farmer_registry, monkeypatch):
    monkeypatch.setenv(P + "SIGNING_ALGORITHM", "HS256")
    with pytest.raises(search.FarmerSearchError, match="RS256 or EdDSA"):
        search.search_farmer(FARMER)
