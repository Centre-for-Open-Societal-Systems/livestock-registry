"""The Celery worker's task modules each run their own event loop in one process, and an asyncpg connection
belongs to the loop that opened it: a notice must succeed on its first attempt whatever ran before it.

Runs the worker's own start-up and task functions, in a process of its own, on a throwaway database of the
PostgreSQL server in FARMER_TEST_DATABASE_URL. Needs the platform's Celery worker package.
"""
import asyncio
import importlib
import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest

SERVER = os.environ.get("FARMER_TEST_DATABASE_URL", "")
FARMER_REGISTER = "f9c6a359-9563-5a43-b0fe-6c7e452037a3"
SECTION = "test_farmer_identity_section"
NOTICES = 12
REQUEUE = (Path(__file__).resolve().parents[1] / "src/openg2p_registry_livestock_extension/meta_data"
           / "registry-inbound-message-rules/requeue_stuck_ingestion.sql")


@pytest.mark.skipif(not SERVER or not importlib.util.find_spec("openg2p_registry_celery_worker"),
                    reason="Requires isolated PostgreSQL and the platform's Celery worker")
def test_notices_succeed_first_time_beside_other_tasks_of_the_worker():
    from sqlalchemy import make_url, text
    from sqlalchemy.ext.asyncio import create_async_engine

    url, name = make_url(SERVER), "oan_worker_test_" + uuid4().hex

    async def admin(statement):
        engine = create_async_engine(url, isolation_level="AUTOCOMMIT")
        async with engine.connect() as connection:
            await connection.execute(text(statement))
        await engine.dispose()

    asyncio.run(admin(f'CREATE DATABASE "{name}"'))
    try:
        worker = {"DB_USERNAME": url.username, "DB_PASSWORD": url.password or "", "DB_HOSTNAME": url.host,
                  "DB_PORT": str(url.port or 5432), "DB_DBNAME": name}
        environment = {**os.environ, "REGISTRY_EXTENSION_MODULE": "openg2p_registry_livestock_extension",
                       "PYTHONPATH": os.pathsep.join(sys.path),
                       **{"REGISTRY_CELERY_WORKERS_" + key: value for key, value in worker.items()}}
        run = subprocess.run([sys.executable, __file__], env=environment, capture_output=True, text=True,
                             timeout=300)
        assert run.returncode == 0, run.stderr[-6000:]
        outcome = json.loads(run.stdout.splitlines()[-1])
        assert outcome["notices"] == [["PROCESSED", 1, None]] * NOTICES, outcome
        assert outcome["change_requests"] == NOTICES, outcome
        assert outcome["own_session"] == ["ok", "ok", "ok"], outcome
        assert outcome["requeued"] == ["PENDING", "PROCESSING", "PENDING", "PROCESSING"], outcome
    finally:
        asyncio.run(admin(f'DROP DATABASE "{name}" WITH (FORCE)'))


def worker_process():
    """What one worker process does: start as the platform and CELERY_IMPORTS start it, then run tasks."""
    importlib.import_module("openg2p_registry_celery_worker.main")
    importlib.import_module("openg2p_registry_extensions.tasks")
    change = importlib.import_module("openg2p_registry_celery_worker.tasks.change_request_ingest_worker")
    ingest = importlib.import_module("openg2p_registry_celery_worker.tasks.ingest_data_worker")

    from openg2p_fastapi_common.context import get_async_session_maker
    from openg2p_fastapi_common.models import BaseORMModel
    from openg2p_registry_celery_worker.engine import Engine
    from openg2p_registry_core.models import (G2PIntakeFormSubmission, G2PRegisterChangeRequest,
                                             G2PRegisterDefinition, G2PRegisterSection,
                                             G2PRegisterUITab, G2PRegisterUITabSection, IncomingClassifiedData,
                                             IncomingEnrichedTransformedData, IncomingRawDataPayload)
    from openg2p_registry_extensions.register_domain.models import G2PRegisterFarmer
    from sqlalchemy import func, select, text
    from sqlalchemy.orm import Session

    database = Engine.get_engine()
    for table in BaseORMModel.metadata.tables.values():  # search indexes need pg_trgm; no task here searches
        table.indexes -= {index for index in table.indexes if "trgm" in str(index.dialect_options["postgresql"]["ops"])}
    BaseORMModel.metadata.create_all(database)
    now = datetime.now()
    with Session(database) as session:
        session.add_all([
            G2PRegisterDefinition(register_id=FARMER_REGISTER, register_mnemonic="Farmer", register_subject="Farmers",
                register_description="Synthetic Farmers", register_purpose="REGISTER", register_rank=1,
                functional_id_generation_required=False, outgest_applicable=False, dedup_is_enabled=False,
                completion_score_required=False, has_image=False, requires_registrant_authentication=False),
            G2PRegisterSection(register_id=FARMER_REGISTER, section_id=SECTION, section_register_id=FARMER_REGISTER,
                section_mnemonic="farmer_identity", section_ui_schema={"panels": [{"widgets": [{"widget": "text", "widget-data-path": "first_name"}]}]}, no_of_verifications_required=0),
            G2PRegisterUITab(tab_id="tab", register_id=FARMER_REGISTER, tab_label="farmer", tab_order=1,
                             is_active=True),
            G2PRegisterUITabSection(tab_section_id="binding", register_id=FARMER_REGISTER, tab_id="tab",
                                    section_id=SECTION, section_order=1)])
        for number in range(NOTICES):
            farmer_id, key = f"FR-{number:010d}", f"notice-{number}"
            session.add_all([
                G2PRegisterFarmer(internal_record_id=f"farmer-{number}", functional_record_id=farmer_id,
                    farmer_id=farmer_id, first_name="Synthetic", record_status="ACTIVE", record_name="Synthetic",
                    search_text="synthetic", created_by="test", created_at=now, last_approved_at=now,
                    last_approved_by="test"),
                IncomingClassifiedData(ingest_id=key, data_model_id="model", partner_id="PARTNER_FARMER_REGISTRY",
                    register_id=FARMER_REGISTER, pipeline_action="UPDATE", section_id=SECTION,
                    internal_record_id=f"farmer-{number}", semantic_pattern_id="pattern", classified_date_time=now,
                    ingestion_status="PENDING", ingestion_number_of_attempts=0),
                IncomingRawDataPayload(ingest_id=key, raw_data_json={"body": {"message": {"payload": {
                    "event_type": "farmer-registry.farmer-profile.v1", "farmer_id": farmer_id,
                    "farmer_reference": {"farmer_id": farmer_id, "record_status": "ACTIVE"}}}}}),
                IncomingEnrichedTransformedData(ingest_id=key, transformed_data_json={
                    "farmer_identity": [{"first_name": "Renamed"}]})])
        session.commit()

    async def own_session():
        async with get_async_session_maker()() as session:
            await session.execute(text("SELECT 1"))

    own = []
    for loop in (ingest._loop, change._loop, ingest._loop):  # the extension's own sessions, from two tasks
        try:
            loop.run_until_complete(own_session())
            own.append("ok")
        except Exception as error:  # noqa: BLE001 - reported to the test
            own.append(type(error).__name__ + ": " + str(error)[:200])

    for number in range(NOTICES):
        for task, ingest_id in ((ingest.ingest_data_worker, "none"), (change.change_request_ingest_worker,
                                                                       f"notice-{number}")):
            try:
                task(ingest_id)
            except Exception as error:  # noqa: BLE001 - the row records the attempt
                print(type(error).__name__, str(error)[:300], file=sys.stderr)

    # What the seed job puts back: rows left in PROCESSING for over an hour, never one that may still be running.
    stored = datetime.now(timezone.utc).replace(tzinfo=None)
    ages = {"stale": stored - timedelta(hours=2), "fresh": stored}
    with Session(database) as session:
        for key, since in ages.items():
            session.add_all([
                IncomingClassifiedData(ingest_id=key, data_model_id="model", partner_id="partner",
                    register_id=FARMER_REGISTER, semantic_pattern_id="pattern", classified_date_time=since,
                    ingestion_status="PROCESSING"),
                G2PIntakeFormSubmission(application_reference=key, form_id="form", register_id=FARMER_REGISTER,
                    created_by="test", submission_source="INGESTION_PIPELINE", first_created_at=since,
                    register_ingest_process_status="PROCESSING", register_ingest_processed_timestamp=since)])
        session.commit()
    with database.begin() as connection:
        connection.exec_driver_sql(REQUEUE.read_text(encoding="utf-8").replace("%", "%%"))

    with Session(database) as session:
        requeued = [session.get(IncomingClassifiedData, key).ingestion_status for key in ages] + [session.scalar(
            select(G2PIntakeFormSubmission.register_ingest_process_status)
            .where(G2PIntakeFormSubmission.application_reference == key)) for key in ages]
        rows = [session.get(IncomingClassifiedData, f"notice-{number}") for number in range(NOTICES)]
        print(json.dumps({
            "notices": [[row.ingestion_status, row.ingestion_number_of_attempts, row.ingestion_latest_error_code]
                        for row in rows],
            "change_requests": session.scalar(select(func.count()).select_from(G2PRegisterChangeRequest)),
            "own_session": own, "requeued": requeued}))


if __name__ == "__main__":
    worker_process()
