"""Submit and approval of an intake: the link, the wait for a missing farmer, and the service token.

The platform's own intake steps are replaced, so only this extension's decisions are exercised.
"""
import asyncio
from types import SimpleNamespace
from unittest import mock

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryErrorCodes  # noqa: E402
from openg2p_registry_core.errors import G2PRegistryException as _Registry  # noqa: E402

from openg2p_registry_livestock_extension import awe_proxy, service_bearer  # noqa: E402

FARMER = "FR-0000000001"
FAN = "0012345678901234"


class _Base:
    calls = []
    service_asked = 0


@pytest.fixture
def validate(monkeypatch):
    async def valid(self, submission_id, session):
        return SimpleNamespace(issues=[], is_valid=True)

    async def finalize(self, submission_id, session, finalized_by=None, **kwargs):
        _Base.calls.append(("finalize", submission_id, kwargs))
        return "finalized"

    async def approve(self, submission_id, session, approved_by=None):
        _Base.calls.append(("approve", submission_id, {}))
        return "approved"

    async def token():
        _Base.service_asked += 1
        return "service-token"

    # The mixins and the platform service below the class under test.
    for name, replacement in (("validate_submission_for_approval_with_session", valid),
                              ("finalize_submission_with_session", finalize),
                              ("approve_submission_with_session", approve)):
        monkeypatch.setattr(awe_proxy.RequiredFieldsMixin if name != "approve_submission_with_session"
                            else awe_proxy.G2PIntakeFormDataService, name, replacement)
    monkeypatch.setattr(service_bearer, "service_bearer", token)
    _Base.calls.clear()
    _Base.service_asked = 0
    return awe_proxy


def run(coro):
    return asyncio.run(coro)


def service(validate, rows, monkeypatch, held=None, here=True):
    instance = object.__new__(validate.FarmerLinkIntakeService)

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


def session():
    return SimpleNamespace(flush=lambda: asyncio.sleep(0))


def good(**kw):
    return SimpleNamespace(**{"farmer_id": FARMER, "fayda_fan_id": None, "fayda_fin": None, **kw})


def validated(validate, monkeypatch, rows):
    return run(service(validate, rows, monkeypatch).validate_submission_for_approval_with_session("s", None))


def submitted(validate, monkeypatch, rows, held=None, db=None, here=True):
    instance = service(validate, rows, monkeypatch, held, here)
    return run(instance.finalize_submission_with_session("s", db or session()))


def test_validate_is_valid_for_one_row(validate, monkeypatch):
    assert validated(validate, monkeypatch, [good()]).is_valid


@pytest.mark.parametrize("rows", [[], [good(), good()]])
def test_validate_reports_a_wrong_number_of_rows(validate, monkeypatch, rows):
    result = validated(validate, monkeypatch, rows)
    assert not result.is_valid and result.issues[0].code == "LIVESTOCK_INTAKE_ROW_REQUIRED"


def test_validate_ignores_other_registers(validate, monkeypatch):
    assert validated(validate, monkeypatch, None).is_valid


def test_submit_links_the_intake_by_the_trimmed_farmer_id(validate, monkeypatch):
    row = good(farmer_id=" " + FARMER, fayda_fan_id=FAN)
    flushed = []
    db = SimpleNamespace(flush=lambda: asyncio.sleep(0, flushed.append(1)))
    assert submitted(validate, monkeypatch, [row], None, db) == "finalized"
    assert (row.farmer_id, row.fayda_fan_id) == (FARMER, FAN)
    assert flushed
    assert _Base.calls[0][2]["required_checked"] is True


def test_submit_goes_through_while_the_farmer_is_still_to_be_added(validate, monkeypatch):
    assert submitted(validate, monkeypatch, [good()], "asked for", here=False) == "finalized"


def test_submit_stops_on_a_fayda_id_that_is_not_the_farmers(validate, monkeypatch):
    with pytest.raises(_Registry) as refused:
        submitted(validate, monkeypatch, [good()], "The Fayda Alias Number entered does not belong")
    assert "does not belong" in refused.value.message and refused.value.code == G2PRegistryErrorCodes.INVALID_REQUEST.value[1]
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
    assert run(instance.finalize_submission_with_session("s", session(), bearer_token="user-token")) == "finalized"
    assert _Base.service_asked == 0 and _Base.calls[0][2]["bearer_token"] == "user-token"
