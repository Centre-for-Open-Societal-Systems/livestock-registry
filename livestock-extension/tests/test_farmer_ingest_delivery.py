"""Farmer deliveries keep a stable identity at registry ingress."""

import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.dialects import postgresql

pytest.importorskip("openg2p_registry_core")

from openg2p_fastapi_common.context import component_registry  # noqa: E402
from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402
from openg2p_registry_core.services import G2PIngestService  # noqa: E402

from openg2p_registry_livestock_extension.pipeline_change_request import install_farmer_ingest  # noqa: E402

PROFILE = "FARMER_REGISTRY_FARMER_PROFILE_V1"


def delivery(event_id, envelope_id="delivery-1", farmer_id="FR-0000000123"):
    return {
        "body": {
            "header": {"message_id": envelope_id},
            "message": {"payload": {
                "event_id": event_id,
                "farmer_id": farmer_id,
                "farmer_reference": {"farmer_id": farmer_id},
            }},
        },
    }


def service_and_session(monkeypatch, model=PROFILE, previous=None):
    saved = list(component_registry)
    install_farmer_ingest()
    service = G2PIngestService.get_component()
    component_registry[:] = saved
    partner = SimpleNamespace(partner_id="registered-sender")
    match = partner, "signature", {}, SimpleNamespace(is_list=False)
    async def match_signature(self, model_id, raw, session, require_signature=False):
        if model == PROFILE:
            return partner, "signature", raw["body"]["message"]["payload"], match[3]
        return match

    monkeypatch.setattr(G2PIngestService, "_match_model_signature_pattern", match_signature)
    monkeypatch.setattr(service, "_match_message_id_pattern",
        lambda raw, _: raw["body"]["message"]["payload"]["event_id"] if model == PROFILE
        else raw["body"]["header"]["message_id"])
    session = SimpleNamespace(
        get=AsyncMock(return_value=SimpleNamespace(data_model_mnemonic=model, response_template_document_id=None)),
        execute=AsyncMock(),
        scalar=AsyncMock(return_value=previous),
    )
    return service, session, match


def test_profile_redelivery_uses_event_id_and_returns_original_receipt(monkeypatch):
    service, session, _ = service_and_session(monkeypatch, previous="original-correlation")
    raw = delivery("approval-1", envelope_id="replacement-envelope")

    async def platform_ingest(self, *args):
        await self._match_model_signature_pattern("profile-model", raw, session, require_signature=False)
        pytest.fail("A replay may not reach the platform insert")

    monkeypatch.setattr(G2PIngestService, "ingest_data", platform_ingest)
    assert asyncio.run(service.ingest_data(PROFILE, raw)) == ("original-correlation", None)
    dialect = postgresql.dialect()
    lock = session.execute.await_args.args[0].compile(dialect=dialect)
    query = session.scalar.await_args.args[0].compile(dialect=dialect)
    assert "pg_advisory_xact_lock" in str(lock)
    assert "farmer-ingest:registered-sender:profile-model:approval-1" in lock.params.values()
    assert "approval-1" in query.params.values()
    assert ("body", "message", "payload", "event_id") in query.params.values()
    assert "replacement-envelope" not in query.params.values()


def test_unverified_profile_repeat_never_reaches_the_insert(monkeypatch):
    service, session, _ = service_and_session(monkeypatch)
    raw = delivery("approval-1", envelope_id="delivery-1")
    insert_calls = []

    async def platform_ingest(self, *args):
        await self._match_model_signature_pattern("profile-model", raw, session, require_signature=False)
        insert_calls.append(raw)
        return "first-correlation", None

    monkeypatch.setattr(G2PIngestService, "ingest_data", platform_ingest)
    first = asyncio.run(service.ingest_data(PROFILE, raw))
    session.scalar.return_value = first[0]
    repeated = asyncio.run(service.ingest_data(PROFILE, raw))

    assert repeated == first
    assert len(insert_calls) == 1


def test_distinct_approval_for_the_same_farmer_can_continue(monkeypatch):
    service, session, _ = service_and_session(monkeypatch)
    raw = delivery("approval-2")
    match = asyncio.run(service._match_model_signature_pattern("profile-model", raw, session, require_signature=False))
    assert match[2] == raw["body"]["message"]["payload"]


@pytest.mark.parametrize("farmer_id", ["TEMP-123", "FR-000000000123", "FR-123456789"])
def test_invalid_farmer_notice_has_a_readable_error_and_is_not_queued(monkeypatch, farmer_id):
    service, session, _ = service_and_session(monkeypatch)
    with pytest.raises(G2PRegistryException, match="FR- followed by exactly 10 digits"):
        asyncio.run(service._match_model_signature_pattern(
            "profile-model", delivery("approval", farmer_id=farmer_id), session
        ))
    session.execute.assert_not_awaited()


def test_odk_keeps_its_existing_pipeline(monkeypatch):
    service, session, match = service_and_session(monkeypatch, model="ODK_INTAKE")
    assert asyncio.run(service._match_model_signature_pattern("odk-model", {}, session)) == match
    session.execute.assert_not_awaited()


def test_profile_seed_extracts_the_published_event_id():
    source = Path(__file__).resolve().parents[1] / "src" / "openg2p_registry_livestock_extension"
    keypaths = source / "meta_data" / "registry-inbound-message-rules" / "incoming_model_key_paths.sql"
    rows = keypaths.read_text(encoding="utf-8").splitlines()
    profile, = [row for row in rows if "'$.body.message.payload',FALSE" in row and "fd7ec2e3-" in row]
    assert "'$.body.message.payload.event_id'" in profile
