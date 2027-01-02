"""A Farmer taken from the Farmer Registry's answer to Livestock's asynchronous search.

The intake template turns the answer's farmer_reference block into the Farmer sections; Submit and approval
send the farmer-only notice for a Farmer this registry does not hold. No network, no database."""
import asyncio
import json
from pathlib import Path

import pytest
from seed_rows import rows
from jinja2 import Environment

PACKAGE = Path(__file__).resolve().parents[1] / "src/openg2p_registry_livestock_extension"

REFERENCE = {
    "farmer_id": "FR-8137503625", "fan": "0000202611240001", "fin": None, "first_name": "Abebe",
    "middle_name": "Kebede", "last_name": "Tadesse", "gender": "Female", "birth_date": "1985-03-15",
    "mobile_number": "912345678", "email": None, "marital_status": "single",
    "geo_lowest_level_value_id": "ET14010101", "geo_code_hierarchy_json": {"l0": "ET"},
}


def render(reference):
    environment = Environment()
    environment.filters["tojson"] = lambda value: json.dumps(value, ensure_ascii=False)
    template = (PACKAGE / "templates/livestock_farmer_search_response_intake.j2").read_text(encoding="utf-8")
    return json.loads(environment.from_string(template).render(expanded={"farmer_reference": reference}))


def test_the_answer_fills_the_two_farmer_sections():
    sections = render(REFERENCE)
    assert set(sections) == {"ls_farmer_identity", "ls_farmer_location"}
    identity = sections["ls_farmer_identity"][0]
    assert identity["farmer_id"] == "FR-8137503625"
    assert identity["fayda_fan_id"] == "0000202611240001"
    assert identity["date_of_birth"] == "1985-03-15"
    assert sections["ls_farmer_location"][0]["geo_lowest_level_value_id"] == "ET14010101"


def test_a_value_the_answer_lacks_is_left_out_and_unlisted_fields_are_not_sent():
    identity = render(REFERENCE)["ls_farmer_identity"][0]
    assert "fayda_fin" not in identity and "email" not in identity and "marital_status" not in identity


def test_estimated_age_arrives_and_is_displayed_read_only():
    identity = render({**REFERENCE, "estimated_age": 41})["ls_farmer_identity"][0]
    assert identity["estimated_age"] == 41
    section = next(r for r in rows("g2p_register_sections") if r["section_id"] == "livestock_farmer_identity_section_01")
    widgets = [w for p in json.loads(section["section_ui_schema"])["panels"] for q in p["panels"] for w in q["widgets"]]
    widget = next(w for w in widgets if w.get("widget-id") == "estimated_age")
    assert widget["widget-readonly"] is True
    assert widget["widget-label"] == "Estimated age"


@pytest.mark.parametrize("age", ["missing", None])
def test_birth_date_without_estimated_age_clears_old_age(age):
    reference = {"farmer_id": "FR-0123456789", "birth_date": "1985-03-15"}
    if age != "missing":
        reference["estimated_age"] = age
    identity = render(reference)["ls_farmer_identity"][0]
    assert "estimated_age" in identity and identity["estimated_age"] is None


def test_no_birth_date_or_estimated_age_leaves_age_out():
    identity = render({"farmer_id": "FR-0123456789"})["ls_farmer_identity"][0]
    assert "estimated_age" not in identity


@pytest.mark.parametrize("reference,age", [
    ({"estimated_age": 0}, 0),
    ({"birth_date": "1985-03-15", "estimated_age": 41}, 41),
])
def test_existing_estimated_age_is_sent(reference, age):
    identity = render({"farmer_id": "FR-0123456789", **reference})["ls_farmer_identity"][0]
    assert identity["estimated_age"] == age


def test_a_mobile_number_without_its_leading_zero_gets_it_and_others_are_kept():
    def mobile(value):
        return render({"farmer_id": "FR-0123456789", "mobile_number": value})["ls_farmer_identity"][0]["mobile_number"]
    assert mobile("912345678") == "0912345678"
    assert mobile("0912345678") == "0912345678" and mobile("+251912345678") == "+251912345678"
    assert mobile("812345678") == "812345678"


def test_a_farmer_with_only_an_id_still_renders():
    sections = render({"farmer_id": "FR-0123456789"})
    assert sections == {"ls_farmer_identity": [{"functional_record_id": "FR-0123456789", "farmer_id": "FR-0123456789"}], "ls_farmer_location": [{}]}


def test_seeded_rows_name_the_template_the_form_the_policies_and_one_binding_per_scope():
    register = "f9c6a359-9563-5a43-b0fe-6c7e452037a3"
    templates = str(rows("incoming_templates"))
    assert "livestock_farmer_search_response_intake.j2" in templates or "livestock_farmer_search_response_intake_document" in templates
    bindings = rows("g2p_registry_awe_policy_configurations")
    keys = {r["policy_key"] for r in bindings}
    approvals = (PACKAGE / "awe_meta_data/70_farmer_from_registry_auto_approve.sql").read_text(encoding="utf-8")
    for key in ("registry.intake_form.livestock-farmer.auto-approve",
                "registry.change_request.livestock-farmer.verified-update-skips-review"):
        assert key in keys and key in approvals
    # Only the identity section has its own binding; the Farmer register's stays REGISTER-wide.
    assert [r["section_id"] for r in bindings if r["policy_scope"] == "SECTION"] == ["livestock_farmer_identity_section_01"]
    assert "$.body.message.payload.farmer_id" in str(rows("incoming_model_register_semantic_patterns"))
    profile = [r for r in rows("incoming_model_semantic_patterns") if r["register_id"] == register]
    assert {r["raw_payload_enricher_class"] for r in profile} == {"G2PFarmerEnricherService"}


@pytest.fixture
def awe_proxy():
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_livestock_extension import awe_proxy

    return awe_proxy


class _Gate:
    """farmer_gate with the register read and the notice replaced."""

    def __init__(self, awe_proxy, monkeypatch, local, configured):
        self.asked = []

        async def local_farmer(session, farmer_id):
            return local

        async def send(farmer_id):
            self.asked.append(farmer_id)

        def search_farmer(farmer_id):
            return {"record_status": "ACTIVE"}

        monkeypatch.setattr(awe_proxy, "search_farmer", search_farmer)
        monkeypatch.setattr(awe_proxy, "local_farmer", local_farmer)
        monkeypatch.setattr(awe_proxy, "send_farmer_notice", send)
        if configured:
            monkeypatch.setenv("REGISTRY_FARMER_REFERENCE_DCI_URL", "http://farmer/dci/sync/search")
        else:
            monkeypatch.delenv("REGISTRY_FARMER_REFERENCE_DCI_URL", raising=False)
        self.run = lambda *ids: asyncio.run(awe_proxy.farmer_gate(None, "FR-0123456789", *ids))


def test_the_gate_asks_for_a_farmer_that_is_not_here_when_configured(awe_proxy, monkeypatch):
    gate = _Gate(awe_proxy, monkeypatch, None, True)
    assert gate.run("0012 3456 7890 1234", None).endswith(
        "is being added from the Farmer Registry. Approve again in five minutes")
    assert gate.asked == ["FR-0123456789"]


def test_the_gate_refuses_a_farmer_that_is_not_here_when_not_configured(awe_proxy, monkeypatch):
    gate = _Gate(awe_proxy, monkeypatch, None, False)
    assert "not switched on" in gate.run(None, None) and gate.asked == []


def test_the_gate_lets_a_farmer_through_whose_ids_agree_and_refuses_one_whose_ids_differ(awe_proxy, monkeypatch):
    gate = _Gate(awe_proxy, monkeypatch, ("0012345678901234", None, "ACTIVE"), True)
    assert gate.run("0012 3456 7890 1234", None) is None and gate.run(None, None) is None
    assert "does not belong to farmer FR-0123456789" in gate.run("9999999999999999", None)
    assert gate.asked == []


def test_a_notice_that_cannot_be_sent_never_stops_submit(awe_proxy, monkeypatch, caplog):
    monkeypatch.delenv("REGISTRY_FARMER_REFERENCE_SIGNING_KEY_FILE", raising=False)
    with caplog.at_level("WARNING"):
        asyncio.run(awe_proxy.send_farmer_notice("FR-0123456789"))
    assert "Farmer notice was not sent: FarmerSearchError" in caplog.text and "FR-0123456789" not in caplog.text
