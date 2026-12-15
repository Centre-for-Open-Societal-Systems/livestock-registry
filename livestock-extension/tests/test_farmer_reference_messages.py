"""Every refusal tells the submitter what is wrong and how to fix it."""

import importlib
import os

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
messages = importlib.import_module(PACKAGE + ".farmer_reference.messages")


def test_not_found_names_the_ids_and_the_fix():
    text = messages.explain("FARMER_REFERENCE_NOT_FOUND",
                            {"farmer_id": "FR-000000000001", "fayda_fin": "001234567890"})
    assert "No farmer with Farmer ID FR-000000000001 and FIN 001234567890" in text
    assert "register them in the Farmer Registry first" in text


def test_mismatch_and_not_approved_name_the_ids():
    ids = {"farmer_id": "FR-000000000001", "fayda_fan_id": "0012345678901234"}
    for code in ("FARMER_REFERENCE_IDENTITY_MISMATCH", "FARMER_REFERENCE_SOURCE_NOT_APPROVED"):
        assert "Farmer ID FR-000000000001 and FAN 0012345678901234" in messages.explain(code, ids)


def test_every_message_is_explained_without_a_raw_code():
    for code in messages.MESSAGES:
        text = messages.explain(code, {"farmer_id": "FR-1"})
        assert "FARMER_REFERENCE_" not in text and "{" not in text


def test_unreachable_source_says_nothing_was_submitted():
    for code in messages.UNAVAILABLE:
        assert "Nothing was submitted" in messages.explain(code)


def test_unknown_code_is_never_shown_and_sentences_pass_through():
    assert "FARMER_REFERENCE_SOMETHING_NEW" not in messages.explain("FARMER_REFERENCE_SOMETHING_NEW")
    assert messages.explain("Fayda FIN: enter exactly 12 digits") == "Fayda FIN: enter exactly 12 digits"


def test_a_system_failure_names_its_reason_without_any_farmer_value():
    from openg2p_registry_livestock_extension.farmer_reference.messages import explain

    text = explain("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", {"farmer_id": "FR-0000000001"}, "ConnectError")
    assert text.endswith("(reason: ConnectError)") and "FR-0000000001" not in text
    assert "(reason" not in explain("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", {"farmer_id": "FR-0000000001"})


def test_a_rejected_answer_names_the_check_that_failed():
    from openg2p_registry_livestock_extension.farmer_reference.messages import explain

    text = explain("FARMER_REFERENCE_RESPONSE_REJECTED", {"farmer_id": "FR-0000000001"}, "the answer's header")
    assert text.endswith("(reason: the answer's header)")
    assert "(reason: source contract incomplete)" in explain("FARMER_REFERENCE_SOURCE_CONTRACT_INCOMPLETE")
