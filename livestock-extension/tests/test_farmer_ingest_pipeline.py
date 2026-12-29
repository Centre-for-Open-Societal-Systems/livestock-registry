"""Farmer notices through the platform's own ingest pipeline, stored in a real database.

Only what lives outside the pipeline is replaced: the Partner Management lookup and the connection
(SQLite instead of PostgreSQL, with the two advisory-lock functions the extension calls answered as no-ops).
"""

import asyncio
import copy
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import event, select, update
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.pool import StaticPool

from openg2p_registry_core.helpers import PatternMatcher
from openg2p_registry_core.models import (
    DataModel,
    IncomingModelKeyPath,
    IncomingRawData,
    IncomingRawDataPayload,
)
from openg2p_registry_core.services import g2p_ingest_service
from openg2p_registry_core.errors import G2PRegistryException
from openg2p_registry_core.services import G2PIngestService
from openg2p_registry_livestock_extension.pipeline_change_request import install_farmer_ingest

PROFILE = "FARMER_REGISTRY_FARMER_PROFILE_V1"
SOURCE = Path(__file__).resolve().parents[1] / "src" / "openg2p_registry_livestock_extension"
KEY_PATHS = SOURCE / "meta_data" / "registry-inbound-message-rules" / "incoming_model_key_paths.sql"
PROFILE_MODEL_ID = "fd7ec2e3-6bd8-530e-98f8-f804dfdf7f1d"


@compiles(UUID, "sqlite")
def _uuid_on_sqlite(element, compiler, **kw):
    return "CHAR(36)"


@compiles(JSONB, "sqlite")
def _jsonb_on_sqlite(element, compiler, **kw):
    return "JSON"


def seeded_profile_key_path():
    """The Farmer profile row of the shipped seed, so the test follows the metadata."""
    row, = [line for line in KEY_PATHS.read_text(encoding="utf-8").splitlines() if PROFILE_MODEL_ID in line]
    key_path_id, data_model_id, message_id, sender, signature, payload, list_elements = (
        value.replace("''", "'") for value in re.findall(r"'((?:[^']|'')*)'", row)
    )
    return IncomingModelKeyPath(
        key_path_id=key_path_id, data_model_id=data_model_id, key_path_for_message_id=message_id,
        key_path_for_sender=sender, key_path_for_signature=signature,
        key_path_for_signature_payload=payload, is_list=False, key_path_for_list_elements=list_elements,
    )


def notice(event_id="approval-1", farmer_id="FR-0000000123", envelope_id="delivery-1"):
    return {
        "body": {
            "header": {"message_id": envelope_id, "sender_id": "farmer-registry", "signature": "signed"},
            "message": {"payload": {
                "event_id": event_id,
                "farmer_id": farmer_id,
                "farmer_reference": {"farmer_id": farmer_id},
            }},
        },
    }


@pytest.fixture()
def pipeline(monkeypatch):
    from openg2p_fastapi_common.context import component_registry

    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)

    @event.listens_for(engine.sync_engine, "connect")
    def answer_advisory_lock(connection, _):
        connection.create_function("hashtextextended", 2, lambda key, seed: 0)
        connection.create_function("pg_advisory_xact_lock", 1, lambda key: None)

    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def prepare():
        async with engine.begin() as connection:
            for model in (DataModel, IncomingModelKeyPath, IncomingRawData, IncomingRawDataPayload):
                await connection.run_sync(model.__table__.create)
        async with sessions.begin() as session:
            session.add(DataModel(data_model_id=PROFILE_MODEL_ID, data_model_mnemonic=PROFILE,
                                  pattern_for_data_model="unused", is_active=True))
            session.add(seeded_profile_key_path())

    asyncio.run(prepare())

    async def registered_sender(self, mnemonic):
        return SimpleNamespace(partner_id=f"partner-{mnemonic}")

    saved_components = list(component_registry)
    monkeypatch.setattr(g2p_ingest_service, "get_async_session_maker", lambda: sessions)
    monkeypatch.setattr(G2PIngestService, "_get_partner_from_partner_mnemonic", registered_sender)
    PatternMatcher()
    install_farmer_ingest()
    yield SimpleNamespace(
        ingest=lambda raw: asyncio.run(G2PIngestService.get_component().ingest_data(PROFILE, copy.deepcopy(raw))),
        run=lambda statement: asyncio.run(_scalars(sessions, statement)),
        key_path_for_message_id=lambda path: asyncio.run(_execute(
            sessions, update(IncomingModelKeyPath).values(key_path_for_message_id=path))),
    )
    component_registry[:] = saved_components
    asyncio.run(engine.dispose())


async def _scalars(sessions, statement):
    async with sessions.begin() as session:
        return (await session.execute(statement)).scalars().all()


async def _execute(sessions, statement):
    async with sessions.begin() as session:
        await session.execute(statement)


def stored_rows(pipeline):
    return pipeline.run(select(IncomingRawData.ingest_message_id))


def test_the_same_notice_twice_is_stored_once_and_gets_the_same_receipt(pipeline):
    first = pipeline.ingest(notice("approval-1", envelope_id="delivery-1"))
    again = pipeline.ingest(notice("approval-1", envelope_id="delivery-2"))
    assert again == first
    assert stored_rows(pipeline) == ["approval-1"]
    assert len(pipeline.run(select(IncomingRawDataPayload.ingest_id))) == 1


def test_a_signed_partner_delivery_is_verified_and_stored_once(pipeline):
    verified = []

    async def verify(partner_id, signature, payload):
        verified.append((partner_id, signature))

    async def deliver():
        return await G2PIngestService.get_component().ingest_data(
            PROFILE, copy.deepcopy(notice()), verify_signature=True, signature_verifier=verify)

    assert asyncio.run(deliver()) == pipeline.ingest(notice(envelope_id="delivery-2"))
    assert verified == [("partner-farmer-registry", "signed")]
    assert stored_rows(pipeline) == ["approval-1"]


def test_a_repeat_is_checked_after_signature_verification(pipeline):
    verified = []

    async def verify(partner_id, signature, payload):
        verified.append(signature)
        if signature != "signed":
            raise G2PRegistryException(code="INVALID_SIGNATURE", message="signature did not verify")

    async def deliver(signature):
        raw = copy.deepcopy(notice("approval-signed-repeat"))
        raw["body"]["header"]["signature"] = signature
        return await G2PIngestService.get_component().ingest_data(
            PROFILE, raw, verify_signature=True, signature_verifier=verify)

    first = asyncio.run(deliver("signed"))
    with pytest.raises(G2PRegistryException, match="signature did not verify"):
        asyncio.run(deliver("wrong"))
    assert asyncio.run(deliver("signed")) == first
    assert verified == ["signed", "wrong", "signed"]
    assert stored_rows(pipeline) == ["approval-signed-repeat"]
    assert len(pipeline.run(select(IncomingRawDataPayload.ingest_id))) == 1


@pytest.mark.parametrize("signature", ["wrong", None])
def test_the_farmer_ingest_override_refuses_a_wrong_or_missing_signature(pipeline, signature):
    calls = []

    async def verify(partner_id, supplied_signature, payload):
        calls.append((partner_id, supplied_signature))
        if supplied_signature != "signed":
            raise G2PRegistryException(code="INVALID_SIGNATURE", message="signature did not verify")

    raw = copy.deepcopy(notice("approval-unsigned"))
    if signature is None:
        del raw["body"]["header"]["signature"]
    else:
        raw["body"]["header"]["signature"] = signature

    async def deliver():
        return await G2PIngestService.get_component().ingest_data(
            PROFILE, raw, verify_signature=True, signature_verifier=verify)

    with pytest.raises(G2PRegistryException):
        asyncio.run(deliver())
    assert calls == [] if signature is None else calls == [("partner-farmer-registry", "wrong")]
    assert stored_rows(pipeline) == []


def test_a_notice_with_a_new_event_id_still_goes_through(pipeline):
    first = pipeline.ingest(notice("approval-1"))
    second = pipeline.ingest(notice("approval-2"))
    assert second != first
    assert sorted(stored_rows(pipeline)) == ["approval-1", "approval-2"]
    assert pipeline.ingest(notice("approval-2")) == second
    assert len(stored_rows(pipeline)) == 2


def test_a_notice_stored_under_its_envelope_id_before_the_change_is_still_recognised(pipeline):
    pipeline.key_path_for_message_id("$.body.header.message_id")
    first = pipeline.ingest(notice("approval-1", envelope_id="delivery-1"))
    pipeline.key_path_for_message_id("$.body.message.payload.event_id")
    assert pipeline.ingest(notice("approval-1", envelope_id="delivery-2")) == first
    assert stored_rows(pipeline) == ["delivery-1"]


def test_a_notice_without_an_event_id_is_refused_and_not_stored(pipeline):
    raw = notice()
    del raw["body"]["message"]["payload"]["event_id"]
    with pytest.raises(G2PRegistryException, match="must have an event ID and matching Farmer IDs"):
        pipeline.ingest(raw)
    assert stored_rows(pipeline) == []


def test_a_notice_with_two_different_farmer_ids_is_refused_and_not_stored(pipeline):
    raw = notice(farmer_id="FR-0000000123")
    raw["body"]["message"]["payload"]["farmer_reference"]["farmer_id"] = "FR-0000000456"
    with pytest.raises(G2PRegistryException, match="must have an event ID and matching Farmer IDs"):
        pipeline.ingest(raw)
    assert stored_rows(pipeline) == []


def test_a_notice_that_names_the_farmer_only_is_stored_once(pipeline):
    raw = notice("approval-3")
    del raw["body"]["message"]["payload"]["farmer_reference"]
    first = pipeline.ingest(raw)
    assert pipeline.ingest(raw) == first
    assert stored_rows(pipeline) == ["approval-3"]


def test_submits_notice_is_stored_once_and_the_seeded_pipeline_turns_it_into_the_farmer(pipeline, monkeypatch, tmp_path):
    """What Submit sends goes through the platform's ingest service, matches the seeded patterns, gets the
    details from the enricher the pattern names and fills the Farmer intake form through the seeded template."""
    import importlib
    import sys

    from cryptography.hazmat.primitives.asymmetric import ed25519
    from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat
    from jinja2 import Environment
    from openg2p_registry_core.interfaces import G2PPayloadEnricherFactory
    from seed_rows import rows

    package = importlib.import_module("openg2p_registry_livestock_extension")
    monkeypatch.setitem(sys.modules, "openg2p_registry_extensions", package)
    awe_proxy = importlib.import_module("openg2p_registry_livestock_extension.awe_proxy")
    search = importlib.import_module(
        "openg2p_registry_livestock_extension.ingestion_pipeline.enricher_services.g2p_livestock_enricher_services")
    key = tmp_path / "key.pem"
    key.write_bytes(ed25519.Ed25519PrivateKey.generate().private_bytes(
        Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()))
    for name, value in {"SENDER_ID": "Live_stock_partner_internal", "SIGNING_KEY_FILE": str(key),
                        "SIGNING_KID": "k1", "SIGNING_ALGORITHM": "EdDSA"}.items():
        monkeypatch.setenv("REGISTRY_FARMER_REFERENCE_" + name, value)
    monkeypatch.setattr(awe_proxy.time, "time", lambda: 3000.0)
    searched = []
    monkeypatch.setattr(search, "search_farmer", lambda farmer_id: searched.append(farmer_id) or {
        "farmer_id": farmer_id, "fan": "0000202611240001", "first_name": "Abebe"})

    asyncio.run(awe_proxy.send_farmer_notice("FR-0000000123"))
    asyncio.run(awe_proxy.send_farmer_notice("FR-0000000123"))  # asked again within five minutes
    stored, = pipeline.run(select(IncomingRawDataPayload.raw_data_json))
    assert stored_rows(pipeline) == ["livestock:FR-0000000123:10"]
    header = stored["body"]["header"]
    assert header["sender_id"] == "Live_stock_partner_internal" and header["signature"].split(".")[1] == ""

    # "Approve again in five minutes": by then the retry is a new delivery, whatever became of the first.
    monkeypatch.setattr(awe_proxy.time, "time", lambda: 3300.0)
    asyncio.run(awe_proxy.send_farmer_notice("FR-0000000123"))
    assert sorted(stored_rows(pipeline)) == ["livestock:FR-0000000123:10", "livestock:FR-0000000123:11"]

    def matches(row_pattern):
        path, expression = row_pattern.split("=>")
        value = stored
        for part in path.removeprefix("$.").split("."):
            value = value[part]
        return bool(re.search(expression, value))

    register, = [r for r in rows("incoming_model_register_semantic_patterns")
                 if r["data_model_id"] == PROFILE_MODEL_ID and matches(r["pattern_for_register"])]
    assert register["key_path_for_record_identifier"] == "$.body.message.payload.farmer_id"
    add, = [r for r in rows("incoming_model_semantic_patterns")
            if r["data_model_id"] == PROFILE_MODEL_ID and matches(r["pattern_for_intake_form"])]
    assert add["intake_form_id"] == "farmer_registry_search_response_form"

    enricher = G2PPayloadEnricherFactory().get_enricher_service(add["raw_payload_enricher_class"])
    enriched = enricher.enrich(stored["body"]["message"]["payload"], None)
    environment = Environment()
    environment.filters["tojson"] = lambda value: json.dumps(value, ensure_ascii=False)
    template = (SOURCE / "templates/livestock_farmer_search_response_intake.j2").read_text(encoding="utf-8")
    sections = json.loads(environment.from_string(template).render(expanded=enriched))
    assert searched == ["FR-0000000123"]
    assert sections["ls_farmer_identity"][0]["functional_record_id"] == "FR-0000000123"
    assert sections["ls_farmer_identity"][0]["fayda_fan_id"] == "0000202611240001"
