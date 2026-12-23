"""A Farmer notice that cannot be applied yet is kept, and notices apply in the order they arrived.

Runs the platform's own change request worker task on a throwaway database of the PostgreSQL server in
FARMER_TEST_DATABASE_URL. Needs the platform's Celery worker package.
"""
import asyncio
import importlib
import importlib.util
import os
import sys
from datetime import datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from seed_rows import rows

SERVER = os.environ.get("FARMER_TEST_DATABASE_URL", "")
FARMER_REGISTER = "f9c6a359-9563-5a43-b0fe-6c7e452037a3"
IDENTITY = "livestock_farmer_identity_section_01"
HEADER = "livestock_farmer_record_header"
TAB = "livestock_farmer_tab"

pytestmark = pytest.mark.skipif(not SERVER or not importlib.util.find_spec("openg2p_registry_celery_worker"),
                                reason="Requires isolated PostgreSQL and the platform's Celery worker")


@pytest.fixture
def registry(monkeypatch, tmp_path):
    """The platform's worker on an empty registry with one active farmer."""
    monkeypatch.setitem(sys.modules, "openg2p_registry_extensions",
                        importlib.import_module("openg2p_registry_livestock_extension"))
    from openg2p_registry_core import models as core
    from openg2p_registry_core import services as core_services
    from openg2p_registry_core.helpers.notification import NotificationHelper
    from openg2p_registry_core.services import G2PAweIntegrationService
    from sqlalchemy import make_url, select, text
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from openg2p_registry_livestock_extension import pipeline_change_request as pipeline
    from openg2p_registry_livestock_extension.register_domain.models import G2PRegisterFarmer

    for name in ("G2PDocumentService", "G2PRegisterService", "G2PRegisterChangeRequestService",
                 "G2PSectionDocumentReconcileService", "G2PChangeRequestWorkerService", "G2PAweIntegrationService",
                 "G2PAttributeValueValidator"):
        service = getattr(core_services, name)  # as the worker's start-up creates them
        if service.get_component() is None:
            service()
    factory = importlib.import_module("openg2p_registry_core.interfaces").G2PRegisterDomainFactory
    if factory.get_component() is None:
        factory()
    assert pipeline.install()
    worker = importlib.import_module("openg2p_registry_celery_worker.tasks.change_request_ingest_worker")
    monkeypatch.setattr(worker, "_process_change_request_ingest_async", worker._process_change_request_ingest_async)
    pipeline.hold_farmer_notices()

    async def nothing(*args, **kwargs):
        return None

    monkeypatch.setattr(NotificationHelper, "dispatch_change_request_notification", nothing)
    monkeypatch.setattr(G2PAweIntegrationService.get_component(), "start_change_request_workflow", nothing)

    url, name, loop = make_url(SERVER), "oan_notice_test_" + uuid4().hex, asyncio.new_event_loop()
    server = url.drivername.startswith("postgresql")

    async def admin(statement):
        engine = create_async_engine(url, isolation_level="AUTOCOMMIT")
        async with engine.connect() as connection:
            await connection.execute(text(statement))
        await engine.dispose()

    if server:
        loop.run_until_complete(admin(f'CREATE DATABASE "{name}"'))
    engine = create_async_engine(url.set(database=name if server else str(tmp_path / "registry.db")))
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(worker, "_session_maker", sessions)
    tables = [core.G2PRegisterDefinition, core.G2PRegisterSection, core.G2PRegisterUITab,
              core.G2PRegisterUITabSection, core.IncomingRawData, core.IncomingClassifiedData,
              core.IncomingEnrichedTransformedData, core.G2PRegisterChangeRequest, G2PRegisterFarmer]
    tables = [model.__table__ for model in tables]
    tables += [table for table_name, table in core.G2PRegisterDefinition.metadata.tables.items()
               if table_name.startswith("g2p_register_change_request_")]
    for table in tables:  # search indexes need pg_trgm; nothing here searches
        table.indexes -= {index for index in table.indexes if "trgm" in str(index.dialect_options["postgresql"]["ops"])}

    async def seed():
        async with engine.begin() as connection:
            await connection.run_sync(core.G2PRegisterDefinition.metadata.create_all, tables=tables)
        now = datetime.now()
        section = {row["section_id"]: row for row in rows("g2p_register_sections")}
        async with sessions() as session, session.begin():
            session.add(core.G2PRegisterDefinition(
                register_id=FARMER_REGISTER, register_mnemonic="Farmer", register_subject="Farmers",
                register_description="Synthetic Farmers", register_purpose="REGISTER", register_rank=1,
                functional_id_generation_required=False, outgest_applicable=False, dedup_is_enabled=False,
                completion_score_required=False, has_image=False, requires_registrant_authentication=False))
            for section_id in (IDENTITY, HEADER):
                row = section[section_id]
                session.add(core.G2PRegisterSection(
                    register_id=FARMER_REGISTER, section_id=section_id, section_register_id=FARMER_REGISTER,
                    section_mnemonic=row["section_mnemonic"], section_ui_schema=_json(row["section_ui_schema"]),
                    no_of_verifications_required=0))
                session.add(core.G2PRegisterUITabSection(
                    tab_section_id=section_id, register_id=FARMER_REGISTER, tab_id=TAB, section_id=section_id,
                    section_order=1))
            session.add(core.G2PRegisterUITab(
                tab_id=TAB, register_id=FARMER_REGISTER, tab_label="farmer", tab_order=1, is_active=True))
            session.add(G2PRegisterFarmer(
                internal_record_id="f-1", functional_record_id="FR-0000000001", farmer_id="FR-0000000001",
                first_name="Abebe", record_status="ACTIVE", record_name="Abebe", search_text="abebe",
                created_by="test", created_at=now, last_approved_at=now, last_approved_by="test"))

    loop.run_until_complete(seed())
    start = datetime.now()

    def notice(minute, status=None, name="Abebe", section_id=IDENTITY, transformed=True):
        """A classified and transformed notice that arrived at this minute."""
        ingest_id = f"notice-{minute}"
        row = {"first_name": name}
        if status:
            row.update(record_status=status, record_status_reason=None)

        async def add():
            async with sessions() as session, session.begin():
                made = [
                    core.IncomingRawData(
                        ingest_id=ingest_id, partner_id="PARTNER_FARMER_REGISTRY", data_model_id="model",
                        ingest_message_id=ingest_id, ingest_correlation_id=ingest_id,
                        receipt_date_time=start + timedelta(minutes=minute)),
                    core.IncomingClassifiedData(
                        ingest_id=ingest_id, data_model_id="model", partner_id="PARTNER_FARMER_REGISTRY",
                        register_id=FARMER_REGISTER, pipeline_action="UPDATE", section_id=section_id,
                        internal_record_id="f-1", semantic_pattern_id="pattern", classified_date_time=start,
                        transformation_status="PROCESSED", ingestion_status="PENDING",
                        ingestion_number_of_attempts=0),
                    ]
                if transformed:
                    made.append(core.IncomingEnrichedTransformedData(
                        ingest_id=ingest_id,
                        transformed_data_json={section[section_id]["section_mnemonic"]: [row]}))
                else:
                    made[1].transformation_status, made[1].ingestion_status = "FAILED", "NOT_APPLICABLE"
                session.add_all(made)

        section = {row["section_id"]: row for row in rows("g2p_register_sections")}
        loop.run_until_complete(add())
        return ingest_id

    def work(ingest_id):
        """One turn of the worker task; returns the notice's row."""
        async def turn():
            try:
                await worker._process_change_request_ingest_async(ingest_id)
            except Exception:  # noqa: BLE001, S110 - the row records it
                pass
            async with sessions() as session:
                return await session.get(core.IncomingClassifiedData, ingest_id)

        return loop.run_until_complete(turn())

    def staff_edit(decision=None):
        """A staff edit of the identity section that waits, or decides it."""
        async def run():
            async with sessions() as session, session.begin():
                if decision:
                    request = await session.get(core.G2PRegisterChangeRequest, "staff-edit")
                    request.approval_status = decision
                    return
                session.add(core.G2PRegisterChangeRequest(
                    change_request_id="staff-edit", register_id=FARMER_REGISTER, tab_id=TAB, section_id=IDENTITY,
                    section_register_id=FARMER_REGISTER, internal_record_id="f-1", created_at=datetime.now(),
                    created_by="officer", change_request_source="STAFF_PORTAL", source_partner_id="staff"))

        loop.run_until_complete(run())

    def approve_all():
        async def run():
            async with sessions() as session, session.begin():
                for request in await session.scalars(select(core.G2PRegisterChangeRequest)):
                    request.approval_status = "APPROVED"

        loop.run_until_complete(run())

    def asked():
        """The status carried by each change request a notice raised, in order."""
        async def read():
            payload = core.G2PRegisterChangeRequest.metadata.tables["g2p_register_change_request_payloads"]
            async with sessions() as session:
                found = await session.execute(select(payload.c.change_payload)
                    .join(core.G2PRegisterChangeRequest,
                          core.G2PRegisterChangeRequest.change_request_id == payload.c.change_request_id)
                    .where(core.G2PRegisterChangeRequest.change_request_id != "staff-edit")
                    .order_by(core.G2PRegisterChangeRequest.created_at))
                return [_json(value)[0].get("record_status") for value, in found]

        return loop.run_until_complete(read())

    yield SimpleNamespace(notice=notice, work=work, staff_edit=staff_edit, approve_all=approve_all,
                          asked=asked)

    loop.run_until_complete(engine.dispose())
    if server:
        loop.run_until_complete(admin(f'DROP DATABASE "{name}" WITH (FORCE)'))
    loop.close()


def _json(value):
    import json

    return json.loads(value) if isinstance(value, str) else value


@pytest.mark.parametrize("decision", ["APPROVED", "REJECTED"])
def test_a_notice_waits_for_a_staff_edit_and_is_applied_after_it(registry, caplog, decision):
    registry.staff_edit()
    ingest_id = registry.notice(1, "INACTIVE")
    with caplog.at_level("INFO"):
        for _ in range(8):
            row = registry.work(ingest_id)
            assert (row.ingestion_status, row.ingestion_number_of_attempts) == ("PENDING", 0)
    assert [r for r in caplog.records if r.levelname == "ERROR"] == []
    assert len([r for r in caplog.records if "waits for" in r.getMessage()]) == 1
    registry.staff_edit(decision)
    row = registry.work(ingest_id)
    assert (row.ingestion_status, row.ingestion_latest_error_code) == ("PROCESSED", None)
    assert registry.asked() == ["INACTIVE"]


def test_the_older_of_two_notices_is_dropped_when_they_are_worked_in_the_wrong_order(registry):
    older, newer = registry.notice(1, "INACTIVE"), registry.notice(2, "ACTIVE")
    assert registry.work(newer).ingestion_status == "PROCESSED"
    row = registry.work(older)
    assert (row.ingestion_status, row.ingestion_latest_error_code) == ("FAILED", "Replaced by a newer notice")
    assert registry.asked() == ["ACTIVE"]


@pytest.mark.parametrize("newer_first", [False, True])
def test_a_newer_notice_without_a_status_keeps_the_older_status(registry, newer_first):
    registry.staff_edit()
    older = registry.notice(1, "INACTIVE")
    assert registry.work(older).ingestion_status == "PENDING"
    newer = registry.notice(2, name="Abeba")
    registry.staff_edit("REJECTED")
    for ingest_id in (newer, older) if newer_first else (older, newer):
        registry.work(ingest_id)
    assert registry.asked() == ["INACTIVE"]


def test_a_status_already_asked_for_is_not_asked_for_again(registry):
    older = registry.notice(1, "INACTIVE")
    assert registry.work(older).ingestion_status == "PROCESSED"
    registry.approve_all()
    assert registry.work(registry.notice(2, name="Abeba")).ingestion_status == "PROCESSED"
    assert registry.asked() == ["INACTIVE", None]


def test_an_older_notice_that_was_never_transformed_is_passed_over(registry):
    registry.notice(1, "INACTIVE", transformed=False)
    assert registry.work(registry.notice(2, name="Abeba")).ingestion_status == "PROCESSED"


def test_another_source_is_left_to_the_platform(registry):
    registry.staff_edit()
    first = registry.notice(1, section_id=HEADER)
    second = registry.notice(2, section_id=IDENTITY)
    row = registry.work(first)
    assert row.ingestion_latest_error_code != "Replaced by a newer notice"
    assert row.ingestion_number_of_attempts == 1
    assert registry.work(second).ingestion_status == "PENDING"
