"""The validate/submit handling of the farmer named on a Livestock intake: link, and ask for a missing farmer.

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
FARMER = "FR-0000000001"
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

    async def approve_submission_with_session(self, submission_id, session, approved_by=None):
        _Base.calls.append(("approve", submission_id, {}))
        return "approved"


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


def run(coro):
    return asyncio.run(coro)


def service(validate, rows, monkeypatch, held=None, here=True):
    instance = validate.FarmerLinkIntakeService()

    async def linked_rows(*args):
        return rows

    async def complete(*args):
        return None

    async def gate(session, farmer_id, fan=None, fin=None):
        return held
    instance._linked_rows, instance.ensure_complete_on_finalize = linked_rows, complete
    async def local(session, farmer_id):
        return ("", "") if here else None
    monkeypatch.setattr(validate, "farmer_gate", gate)
    monkeypatch.setattr(validate, "local_farmer", local)
    return instance


def good(**kw):
    return SimpleNamespace(**{"farmer_id": FARMER, "fayda_fan_id": None, "fayda_fin": None, **kw})


def validated(validate, monkeypatch, rows):
    return run(service(validate, rows, monkeypatch).validate_submission_for_approval_with_session("s", None))


def submitted(validate, monkeypatch, rows, held=None, session=None, here=True):
    return run(service(validate, rows, monkeypatch, held, here).finalize_submission_with_session("s", session))


def test_validate_is_valid_for_one_row(validate, monkeypatch):
    assert validated(validate, monkeypatch, [good()]).is_valid


@pytest.mark.parametrize("rows", [[], [good(), good()]])
def test_validate_reports_a_wrong_number_of_rows(validate, monkeypatch, rows):
    result = validated(validate, monkeypatch, rows)
    assert not result.is_valid and result.issues[0].code == "LIVESTOCK_INTAKE_ROW_REQUIRED"


def test_validate_ignores_other_registers(validate, monkeypatch):
    assert validated(validate, monkeypatch, None).is_valid


def test_submit_links_the_intake_by_the_normalized_ids(validate, monkeypatch):
    row = good(farmer_id=" " + FARMER, fayda_fan_id="0012 3456 7890 1234", fayda_fin="")
    flushed = []
    session = SimpleNamespace(flush=lambda: asyncio.sleep(0, flushed.append(1)))
    assert submitted(validate, monkeypatch, [row], None, session) == "finalized"
    assert (row.farmer_id, row.fayda_fan_id, row.fayda_fin) == (FARMER, FAN, "")
    assert flushed
    assert _Base.calls[0][2]["required_checked"] is True


def session():
    return SimpleNamespace(flush=lambda: asyncio.sleep(0))


def test_submit_goes_through_while_the_farmer_is_still_to_be_added(validate, monkeypatch):
    assert submitted(validate, monkeypatch, [good()], "asked for", session(), here=False) == "finalized"


def test_submit_stops_on_a_fayda_id_that_is_not_the_farmers(validate, monkeypatch):
    with pytest.raises(_Registry) as refused:
        submitted(validate, monkeypatch, [good()], "The Fayda Alias Number entered does not belong", session())
    assert "does not belong" in refused.value.message and refused.value.code == "INVALID_REQUEST"
    assert _Base.calls == []


def approved(validate, monkeypatch, rows, held=None):
    return run(service(validate, rows, monkeypatch, held).approve_submission_with_session("s", None))


def test_approval_is_refused_until_the_farmer_is_added(validate, monkeypatch):
    with pytest.raises(_Registry) as refused:
        approved(validate, monkeypatch, [good()], "The farmer is not here yet")
    assert refused.value.message == "The farmer is not here yet"
    assert not [call for call in _Base.calls if call[0] == "approve"]


@pytest.mark.parametrize("rows", [None, [good()]])
def test_approval_goes_through_for_a_farmer_that_is_here_and_for_other_registers(validate, monkeypatch, rows):
    assert approved(validate, monkeypatch, rows) == "approved"


@pytest.mark.parametrize("rows", [[], [good(), good()]])
def test_submit_fails_closed_on_zero_or_two_rows(validate, monkeypatch, rows):
    with pytest.raises(_Registry) as refused:
        submitted(validate, monkeypatch, rows)
    assert "exactly one Livestock record" in refused.value.message and _Base.calls == []


@pytest.mark.parametrize("farmer_id", ["", None, "FR-1"])
def test_submit_fails_closed_on_a_blank_or_malformed_farmer_id(validate, monkeypatch, farmer_id):
    with pytest.raises(_Registry) as refused:
        submitted(validate, monkeypatch, [good(farmer_id=farmer_id)])
    assert "Farmer ID" in refused.value.message and _Base.calls == []


def test_submit_of_another_register_is_not_checked(validate, monkeypatch):
    assert submitted(validate, monkeypatch, None, "never") == "finalized"


def test_an_ingested_intake_has_no_bearer_so_the_service_token_is_used(validate, monkeypatch):
    assert submitted(validate, monkeypatch, None) == "finalized"
    assert _Base.service_asked == 1 and _Base.calls[0][2]["bearer_token"] == "service-token"


def test_a_signed_in_users_bearer_is_kept_and_no_service_token_is_asked(validate, monkeypatch):
    instance = service(validate, None, monkeypatch)
    assert run(instance.finalize_submission_with_session("s", None, bearer_token="user-token")) == "finalized"
    assert _Base.service_asked == 0 and _Base.calls[0][2]["bearer_token"] == "user-token"
