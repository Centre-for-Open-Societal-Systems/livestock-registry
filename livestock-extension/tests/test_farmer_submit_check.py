"""The one Farmer Registry search in farmer_gate drives Submit and approval."""

import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_livestock_extension import awe_proxy  # noqa: E402
from openg2p_registry_livestock_extension.ingestion_pipeline.enricher_services import (  # noqa: E402
    g2p_livestock_enricher_services as search,
)

FARMER = "FR-0000000042"
FAN = "1234567890123456"
OTHER_FAN = "1234567890123457"
PREFIX = "REGISTRY_FARMER_REFERENCE_"


def run(awaitable):
    return asyncio.run(awaitable)


@pytest.fixture
def registry(monkeypatch, tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private = tmp_path / "lookup-private.pem"
    private.write_bytes(key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()))
    for name, value in {
        "DCI_URL": "https://synthetic-farmer.invalid/search", "SENDER_ID": "synthetic-livestock",
        "SOURCE_ID": "synthetic-farmer", "SIGNING_KID": "synthetic-livestock-key",
        "CONSENT_AUDIENCE": "synthetic-consent", "CONSENT_CONTROLLER": "synthetic-controller",
        "CONSENT_PURPOSE": "synthetic-test", "CONSENT_SCOPES": "farmer_reference",
        "SIGNING_KEY_FILE": str(private),
    }.items():
        monkeypatch.setenv(PREFIX + name, value)
    state = {"records": [], "unreachable": False, "notices": [], "searches": 0}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def raise_for_status(self):
            return None

        def iter_bytes(self):
            yield b"{}"

    class Client:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def stream(self, *args, **kwargs):
            if state["unreachable"]:
                raise httpx.ConnectError("offline")
            return Response()

    monkeypatch.setattr(search.httpx, "Client", Client)
    def verified_records(*_):
        state["searches"] += 1
        return state["records"]
    monkeypatch.setattr(search, "verify_answer", verified_records)
    async def no_local(*_):
        return None
    monkeypatch.setattr(awe_proxy, "local_farmer", no_local)
    async def notice(farmer_id):
        state["notices"].append(farmer_id)
    monkeypatch.setattr(awe_proxy, "send_farmer_notice", notice)
    return state


def record(farmer_id=FARMER, fan=FAN, status="ACTIVE"):
    return {"farmer_reference": {
        "source_record_id": "synthetic-source-id", "farmer_id": farmer_id, "fan": fan,
        "record_status": status, "approved_at": (datetime.now(UTC) - timedelta(seconds=3)).isoformat(),
    }}


def test_unknown_id_is_submitted_and_approval_gets_reason_without_notice(registry, monkeypatch):
    registry["records"] = []
    row = SimpleNamespace(farmer_id=FARMER, fayda_fan_id=None, fayda_fin=None)
    instance = object.__new__(awe_proxy.FarmerLinkIntakeService)
    async def linked(*_):
        return [row]
    async def complete(*_):
        return None
    async def finalized(*_args, **_kwargs):
        return "finalized"
    instance._linked_rows = linked
    instance.ensure_complete_on_finalize = complete
    # The base Submit is a stub; the extension's real identity gate runs first.
    monkeypatch.setattr(awe_proxy.RequiredFieldsMixin, "finalize_submission_with_session", finalized)
    assert run(instance.finalize_submission_with_session("submission", SimpleNamespace(
        flush=lambda: asyncio.sleep(0)), bearer_token="token")) == "finalized"
    assert registry["notices"] == [FARMER] and registry["searches"] == 1
    registry["notices"].clear()
    approval = run(instance.approval_hold("submission", SimpleNamespace()))
    assert "No approved farmer with this Farmer ID" in approval
    assert "Reject this intake, or approve it once the farmer is approved there" in approval
    assert registry["notices"] == []


def test_inactive_farmer_is_refused_at_submit(registry):
    registry["records"] = [record(status="INACTIVE")]
    assert "inactive in the Farmer Registry" in run(awe_proxy.farmer_gate(None, FARMER))
    assert registry["notices"] == []


def test_unreachable_registry_still_allows_submit_and_approval_waits(registry):
    registry["unreachable"] = True
    submit = run(awe_proxy.farmer_gate(None, FARMER))
    approval = run(awe_proxy.farmer_gate(None, FARMER))
    assert "being added" in submit and "being added" in approval
    assert registry["notices"] == [FARMER, FARMER]


def test_lookup_switched_off_does_not_stop_submit_and_holds_approval(registry, monkeypatch):
    monkeypatch.delenv(PREFIX + "DCI_URL")
    row = SimpleNamespace(farmer_id=FARMER, fayda_fan_id=None, fayda_fin=None)
    instance = object.__new__(awe_proxy.FarmerLinkIntakeService)
    async def linked(*_):
        return [row]
    async def complete(*_):
        return None
    async def finalized(*_args, **_kwargs):
        return "finalized"
    instance._linked_rows = linked
    instance.ensure_complete_on_finalize = complete
    monkeypatch.setattr(awe_proxy.RequiredFieldsMixin, "finalize_submission_with_session", finalized)
    assert run(instance.finalize_submission_with_session("submission", SimpleNamespace(
        flush=lambda: asyncio.sleep(0)), bearer_token="token")) == "finalized"
    assert "not switched on" in run(awe_proxy.farmer_gate(None, FARMER))
    assert registry["notices"] == []


def test_fan_is_refused_when_farmer_arrives_with_another_local_fan(monkeypatch):
    async def local(*_):
        return OTHER_FAN, None, "ACTIVE"
    monkeypatch.setattr(awe_proxy, "local_farmer", local)
    problem = run(awe_proxy.farmer_gate(None, FARMER, FAN))
    assert "does not belong" in problem and FAN not in problem and OTHER_FAN not in problem


def test_fan_fill_at_submit_reads_a_local_active_farmer(monkeypatch):
    row = SimpleNamespace(farmer_id=FARMER, fayda_fan_id=None, fayda_fin=None)
    session = SimpleNamespace(flush=lambda: asyncio.sleep(0))
    async def local(*_):
        return FAN, None, "ACTIVE"
    monkeypatch.setattr(awe_proxy, "local_farmer", local)
    instance = object.__new__(awe_proxy.FarmerLinkIntakeService)
    async def linked(*_):
        return [row]
    async def complete(*_):
        return None
    async def gate(*_args, **_kwargs):
        return None
    async def finalized(*_args, **_kwargs):
        return "finalized"
    instance._linked_rows = linked
    instance.ensure_complete_on_finalize = complete
    monkeypatch.setattr(awe_proxy, "farmer_gate", gate)
    monkeypatch.setattr(awe_proxy.RequiredFieldsMixin, "finalize_submission_with_session", finalized)
    run(instance.finalize_submission_with_session("submission", session, bearer_token="token"))
    assert row.fayda_fan_id == FAN


def test_fan_fill_at_approval_reads_a_local_active_farmer(monkeypatch):
    row = SimpleNamespace(farmer_id=FARMER, fayda_fan_id=None, fayda_fin=None)
    async def local(*_):
        return FAN, None, "ACTIVE"
    async def linked(*_):
        return [row]
    async def hold(*_):
        return None
    async def approved(*_args, **_kwargs):
        return "approved"
    monkeypatch.setattr(awe_proxy, "local_farmer", local)
    monkeypatch.setattr(awe_proxy.G2PIntakeFormDataService, "approve_submission_with_session", approved)
    instance = object.__new__(awe_proxy.FarmerLinkIntakeService)
    instance._linked_rows = linked
    instance.approval_hold = hold
    assert run(instance.approve_submission_with_session("submission", SimpleNamespace())) == "approved"
    assert row.fayda_fan_id == FAN
