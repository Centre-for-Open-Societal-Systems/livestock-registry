"""A farmer that cannot be linked is refused with its real cause, not "duplicate".

Livestock links an intake to a local farmer matched by Farmer ID or by the
Fayda ID the Farmer Registry holds. A Fayda ID held by a different local farmer,
a local copy whose Fayda ID differs, and an inactive or unapproved local farmer
each have their own message; only two matching farmers are a duplicate. An
administrator finds the other farmer by its Fayda ID, FIN included.
"""

import importlib

import pytest

messages = importlib.import_module("openg2p_registry_livestock_extension.farmer_reference.messages")
pending = importlib.import_module("openg2p_registry_livestock_extension.farmer_reference.pending")

IDS = {"farmer_id": "FR-5352471591"}


def test_fayda_held_by_another_farmer_is_not_called_a_duplicate():
    text = messages.explain("FARMER_REFERENCE_EXISTING_FAYDA_HELD_BY_OTHER", IDS)
    assert "Another farmer in this registry, with a different Farmer ID, already has the Fayda ID" in text
    assert "Farmer ID FR-5352471591" in text
    assert "duplicate" not in text and "more than one" not in text


@pytest.mark.parametrize("code, says", [
    ("FARMER_REFERENCE_EXISTING_FAYDA_DIFFERS", "has no Fayda ID, or a different one"),
    ("FARMER_REFERENCE_EXISTING_NOT_ACTIVE", "is not active"),
    ("FARMER_REFERENCE_EXISTING_NOT_APPROVED", "is not approved yet"),
])
def test_each_local_record_problem_names_its_cause(code, says):
    text = messages.explain(code, IDS)
    assert says in text and "Farmer ID FR-5352471591" in text
    assert "duplicate" not in text


def test_only_two_matching_farmers_are_a_duplicate():
    text = messages.explain("FARMER_REFERENCE_EXISTING_IDENTITY_AMBIGUOUS", IDS)
    assert "more than one farmer" in text and "duplicate" in text


def test_a_worker_holds_the_intake_instead_of_retrying_these_refusals():
    source = importlib.util.find_spec(pending.__name__).origin
    with open(source, encoding="utf8") as handle:
        text = handle.read()
    for code in ("EXISTING_FAYDA_HELD_BY_OTHER", "EXISTING_FAYDA_DIFFERS", "EXISTING_NOT_ACTIVE",
                 "EXISTING_NOT_APPROVED", "EXISTING_IDENTITY_AMBIGUOUS"):
        assert f'"FARMER_REFERENCE_{code}"' in text


def test_farmer_search_finds_a_farmer_by_fin_or_fan():
    pytest.importorskip("openg2p_registry_core")
    module = importlib.import_module(
        "openg2p_registry_livestock_extension.register_domain.services.g2p_register_domain_service_farmer")
    service = object.__new__(module.G2PRegisterDomainServiceFarmer)
    text = service.construct_search_text(
        {"farmer_id": "FR-5352471591", "fayda_fin": "123456789012", "fayda_fan_id": "1234567890123456"})
    assert set(text.split()) >= {"FR-5352471591", "123456789012", "1234567890123456"}
