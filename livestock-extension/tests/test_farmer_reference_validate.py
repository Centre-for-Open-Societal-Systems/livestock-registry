"""The validate/submit check of the farmer named on a Livestock intake.

The platform is not needed: its base classes are replaced by small stand-ins while the
module is imported, then removed again so no other test sees them.
"""
import asyncio
import importlib
import sys
import types
from types import SimpleNamespace

import pytest

PACKAGE = "openg2p_registry_livestock_extension"
FARMER = "FR-000000000001"
FAN = "0012345678901234"


class _Registry(Exception):
    def __init__(self, code=None, message=None):
        super().__init__(message)
        self.code, self.message = code, message


class _Base:
    calls = []
    service_asked = 0

    async def validate_submission_for_approval_with_session(self, submission_id, session):
        return SimpleNamespace(issues=[], is_valid=True)

    async def finalize_submission_with_session(self, submission_id, session, finalized_by=None, **kwargs):
        _Base.calls.append(("finalize", submission_id, kwargs))
        return "finalized"


async def _service_bearer():
    _Base.service_asked += 1
    return "service-token"


def _module(name, **attrs):
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    return module


@pytest.fixture
def validate(monkeypatch):
    mixin = lambda name: type(name, (), {})
    stubs = {
        "openg2p_registry_core": _module("openg2p_registry_core"),
        "openg2p_registry_core.errors": _module("openg2p_registry_core.errors", G2PRegistryException=_Registry,
            G2PRegistryErrorCodes=SimpleNamespace(INVALID_REQUEST=SimpleNamespace(value=("1", "INVALID_REQUEST")))),
        "openg2p_registry_core.services": _module("openg2p_registry_core.services"),
        "openg2p_registry_core.services.intake_form_data_service":
            _module("openg2p_registry_core.services.intake_form_data_service", G2PIntakeFormDataService=_Base),
        "openg2p_registry_core.schemas": _module("openg2p_registry_core.schemas"),
        "openg2p_registry_core.schemas.intake_form": _module("openg2p_registry_core.schemas.intake_form",
            IntakeSubmissionValidationIssue=lambda **kw: SimpleNamespace(**kw)),
        PACKAGE + ".direct_approval": _module("direct_approval", DirectApprovalClosed=mixin("DirectApprovalClosed")),
        PACKAGE + ".fayda_id_view": _module("fayda_id_view", FaydaIdMixin=mixin("FaydaIdMixin")),
        PACKAGE + ".intake_upsert_hook": _module("intake_upsert_hook", IntakeUpsertHook=mixin("IntakeUpsertHook")),
        PACKAGE + ".required_intake": _module("required_intake", RequiredFieldsMixin=mixin("RequiredFieldsMixin")),
        PACKAGE + ".service_bearer": _module("service_bearer", service_bearer=_service_bearer),
    }
    name = PACKAGE + ".farmer_reference.validate"
    for key, value in stubs.items():
        monkeypatch.setitem(sys.modules, key, value)
    monkeypatch.delitem(sys.modules, name, raising=False)
    module = importlib.import_module(name)
    _Base.calls.clear()
    _Base.service_asked = 0
    yield module
    sys.modules.pop(name, None)


def lookup_that(result=None, error=None):
    profile = importlib.import_module(PACKAGE + ".farmer_reference.profile")

    class Client:
        config = SimpleNamespace(timeout_seconds=0.05)
        asked = []

        async def lookup(self, farmer_id, uid, fin=None):
            self.asked.append((farmer_id, uid, fin))
            if error == "slow":
                await asyncio.sleep(1)
            if error:
                raise profile.FarmerReferenceError(error)
            return result
    return Client()


def run(coro):
    return asyncio.run(coro)


def test_a_farmer_found_in_the_registry_is_accepted_with_the_declared_ids(validate):
    client = lookup_that(SimpleNamespace())
    assert run(validate.farmer_problem({"farmer_id": FARMER, "fayda_fan_id": " 0012 3456 7890 1234"}, client)) is None
    assert client.asked == [(FARMER, FAN, None)]


def test_a_farmer_without_a_fayda_id_is_looked_up_by_farmer_id(validate):
    client = lookup_that(SimpleNamespace())
    assert run(validate.farmer_problem({"farmer_id": FARMER}, client)) is None
    assert client.asked == [(FARMER, None, None)]


@pytest.mark.parametrize("code, issue, words", [
    ("FARMER_REFERENCE_NOT_FOUND", "FARMER_NOT_FOUND", "No farmer with Farmer ID " + FARMER),
    ("FARMER_REFERENCE_SOURCE_NOT_APPROVED", "FARMER_NOT_FOUND", "not approved yet"),
    ("FARMER_REFERENCE_IDENTITY_MISMATCH", "FARMER_IDENTITY_MISMATCH", "different farmers"),
    ("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", "LOOKUP_UNAVAILABLE", "could not be reached"),
    ("FARMER_REFERENCE_RESPONSE_SIGNATURE_INVALID", "LOOKUP_UNAVAILABLE", "could not be verified"),
    ("FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED", "LOOKUP_UNAVAILABLE", "not configured"),
])
def test_a_refusal_has_an_issue_code_and_a_readable_sentence(validate, code, issue, words):
    found, sentence = run(validate.farmer_problem({"farmer_id": FARMER}, lookup_that(error=code)))
    assert found == issue and words in sentence and "FARMER_REFERENCE_" not in sentence


def test_a_slow_registry_is_reported_as_unavailable(validate):
    found, sentence = run(validate.farmer_problem({"farmer_id": FARMER}, lookup_that(error="slow")))
    assert found == "LOOKUP_UNAVAILABLE" and "Nothing was submitted" in sentence


def test_a_missing_or_malformed_farmer_id_is_refused_without_a_lookup(validate):
    client = lookup_that(SimpleNamespace())
    for identity, words in (({"fayda_fan_id": FAN}, "Farmer ID: enter"), ({"farmer_id": "FR-1"}, "FR- followed by exactly 10")):
        _, sentence = run(validate.farmer_problem(identity, client))
        assert words in sentence
    assert client.asked == []


def test_an_unexpected_failure_never_escapes_or_leaks_its_text(validate, monkeypatch):
    def broken():
        raise RuntimeError("secret detail")
    monkeypatch.setattr(validate, "configured_lookup", broken)
    found, sentence = run(validate.farmer_problem({"farmer_id": FARMER}))
    assert found == "LOOKUP_UNAVAILABLE" and "secret" not in sentence


def service(validate, rows, monkeypatch, problem):
    instance = validate.FarmerLinkIntakeService()

    async def linked_rows(*args):
        return rows

    async def complete(*args):
        return None

    async def answer(identity, lookup=None):
        return problem
    instance._linked_rows, instance.ensure_complete_on_finalize = linked_rows, complete
    monkeypatch.setattr(validate, "farmer_problem", answer)
    return instance


def good(**kw):
    return SimpleNamespace(**{"farmer_id": FARMER, "fayda_fan_id": None, "fayda_fin": None,
                              **kw})


def validated(validate, monkeypatch, rows, problem=None):
    return run(service(validate, rows, monkeypatch, problem).validate_submission_for_approval_with_session("s", None))


def submitted(validate, monkeypatch, rows, problem=None, session=None):
    return run(service(validate, rows, monkeypatch, problem).finalize_submission_with_session("s", session))


def test_validate_adds_an_issue_for_an_unknown_farmer(validate, monkeypatch):
    result = validated(validate, monkeypatch, [good()], ("FARMER_NOT_FOUND", "No farmer."))
    assert result.is_valid is False
    assert [(issue.code, issue.message) for issue in result.issues] == [("FARMER_NOT_FOUND", "No farmer.")]


def test_validate_leaves_a_blank_farmer_id_to_the_required_field_check(validate, monkeypatch):
    result = validated(validate, monkeypatch, [good(farmer_id=None)], ("X", "never asked"))
    assert result.is_valid and not result.issues


@pytest.mark.parametrize("rows", [[], [good(), good()]])
def test_validate_reports_a_wrong_number_of_rows(validate, monkeypatch, rows):
    result = validated(validate, monkeypatch, rows)
    assert not result.is_valid and result.issues[0].code == "LIVESTOCK_INTAKE_ROW_REQUIRED"


def test_validate_ignores_other_registers(validate, monkeypatch):
    assert validated(validate, monkeypatch, None, ("X", "never")).is_valid


def test_submit_links_the_intake_by_the_normalized_ids(validate, monkeypatch):
    row = good(farmer_id=" " + FARMER, fayda_fan_id="0012 3456 7890 1234", fayda_fin="")
    flushed = []
    session = SimpleNamespace(flush=lambda: asyncio.sleep(0, flushed.append(1)))
    assert submitted(validate, monkeypatch, [row], None, session) == "finalized"
    assert (row.farmer_id, row.fayda_fan_id, row.fayda_fin) == (FARMER, FAN, "")
    assert flushed
    assert _Base.calls[0][2]["required_checked"] is True


def test_submit_is_refused_with_the_sentence_and_does_not_continue(validate, monkeypatch):
    row = good()
    with pytest.raises(_Registry) as refused:
        submitted(validate, monkeypatch, [row], ("FARMER_NOT_FOUND", "No farmer with these IDs."))
    assert refused.value.message == "No farmer with these IDs." and refused.value.code == "INVALID_REQUEST"
    assert _Base.calls == []


@pytest.mark.parametrize("rows", [[], [good(), good()]])
def test_submit_fails_closed_on_zero_or_two_rows(validate, monkeypatch, rows):
    with pytest.raises(_Registry) as refused:
        submitted(validate, monkeypatch, rows)
    assert "exactly one Livestock record" in refused.value.message and _Base.calls == []


def test_submit_fails_closed_on_a_blank_farmer_id_without_a_lookup(validate, monkeypatch):
    client = lookup_that(SimpleNamespace())
    monkeypatch.setattr(validate, "configured_lookup", lambda: client)
    instance = validate.FarmerLinkIntakeService()

    async def linked_rows(*args):
        return [good(farmer_id="")]

    async def complete(*args):
        return None
    instance._linked_rows, instance.ensure_complete_on_finalize = linked_rows, complete
    with pytest.raises(_Registry) as refused:
        run(instance.finalize_submission_with_session("s", None))
    assert "Farmer ID: enter" in refused.value.message and client.asked == [] and _Base.calls == []


def test_submit_of_another_register_is_not_checked(validate, monkeypatch):
    assert submitted(validate, monkeypatch, None, ("X", "never")) == "finalized"


def test_an_ingested_intake_has_no_bearer_so_the_service_token_is_used(validate, monkeypatch):
    assert submitted(validate, monkeypatch, None) == "finalized"
    assert _Base.service_asked == 1 and _Base.calls[0][2]["bearer_token"] == "service-token"


def test_a_signed_in_users_bearer_is_kept_and_no_service_token_is_asked(validate, monkeypatch):
    instance = service(validate, None, monkeypatch, None)
    assert run(instance.finalize_submission_with_session("s", None, bearer_token="user-token")) == "finalized"
    assert _Base.service_asked == 0 and _Base.calls[0][2]["bearer_token"] == "user-token"
