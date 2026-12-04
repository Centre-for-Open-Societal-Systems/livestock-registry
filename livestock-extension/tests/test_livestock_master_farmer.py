"""Livestock is a child register of Farmer, linked through link_internal_record_id."""
import importlib
import os
import re
import unittest
from pathlib import Path

import pytest
from sqlalchemy import String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

PACKAGE = "openg2p_registry_livestock_extension"
if os.environ.get("REGISTRY_EXTENSION_MODULE", PACKAGE) != PACKAGE:
    pytest.skip("Livestock register ids", allow_module_level=True)

ROOT = Path(__file__).resolve().parents[2]
META = ROOT / "livestock-extension" / "src" / PACKAGE / "meta_data"
MIGRATIONS = ROOT / "docker" / "db-seed" / "migrations"
FARMER = "f9c6a359-9563-5a43-b0fe-6c7e452037a3"
LIVESTOCK = "997676d3-7008-59f9-b23e-613ad79bbb08"

projection = importlib.import_module(PACKAGE + ".farmer_reference.projection")
Error = importlib.import_module(PACKAGE + ".farmer_reference.profile").FarmerReferenceError


def _sql(path: Path) -> str:
    return re.sub(r"^\s*--.*$", "", path.read_text(encoding="utf-8"), flags=re.M)


def _definitions() -> dict[str, tuple[str, str]]:
    """register_id -> (mnemonic, master_register_id) from the seed rows."""
    sql = _sql(META / "register-metadata" / "g2p_register_definitions.sql")
    rows = re.findall(r"^\('([0-9a-f-]+)','(\w+)','[^']*','[^']*',(NULL|'[0-9a-f-]+'),", sql, re.M)
    return {rid: (name, master.strip("'") if master != "NULL" else None) for rid, name, master in rows}


def test_seed_makes_livestock_a_child_of_farmer():
    rows = _definitions()
    assert rows[LIVESTOCK] == ("Livestock", FARMER)
    assert rows[FARMER] == ("Farmer", None)
    # Animal, events and the rest stay under Livestock.
    children = [name for name, master in rows.values() if master == LIVESTOCK]
    assert {"Animal", "HealthEvent", "Vaccination", "VitalEvent", "Breeding"} <= set(children)


def test_existing_databases_get_the_master_from_the_overlay():
    overlay = META / "zz-oan" / "12_livestock_master_farmer.sql"
    sql = " ".join(_sql(overlay).split())
    assert f"""SET "master_register_id" = '{FARMER}'""" in sql
    assert f"""WHERE "register_id" = '{LIVESTOCK}'""" in sql
    # Nothing later puts Livestock back at the top level.
    for path in sorted((META / "zz-oan").glob("*.sql")):
        if path.name > overlay.name:
            assert "master_register_id" not in _sql(path), path.name


def test_migration_copies_farmer_uuid_into_the_link():
    path = MIGRATIONS / "0014_livestock_link_to_farmer.sql"
    sql = " ".join(_sql(path).split())
    assert 'UPDATE "public"."g2p_register_livestocks" l SET link_internal_record_id = l.farmer_uuid' in sql
    assert 'f.internal_record_id = l.farmer_uuid' in sql
    assert "g2p_intake_form_livestocks" not in sql and "history" not in sql
    # After 0013 (animal sex); later migrations may follow it.
    names = sorted(p.name for p in MIGRATIONS.glob("*.sql"))
    assert names.index(path.name) == names.index("0013_animal_sex_codes.sql") + 1


class Base(DeclarativeBase):
    pass


class Farmer(Base):
    __tablename__ = "farmers"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    farmer_id: Mapped[str] = mapped_column(String)
    fayda_fan_id: Mapped[str] = mapped_column(String)
    record_status: Mapped[str] = mapped_column(String)
    last_approved_at: Mapped[str] = mapped_column(String, nullable=True)
    last_approved_by: Mapped[str] = mapped_column(String, nullable=True)
    first_name: Mapped[str] = mapped_column(String, nullable=True)
    middle_name: Mapped[str] = mapped_column(String, nullable=True)
    last_name: Mapped[str] = mapped_column(String, nullable=True)


class Holding(Base):
    """The live Livestock row: farmer_uuid plus the platform's parent link."""
    __tablename__ = "holdings"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    link_internal_record_id: Mapped[str] = mapped_column(String, nullable=True)
    farmer_uuid: Mapped[str] = mapped_column(String, nullable=True)
    farmer_id: Mapped[str] = mapped_column(String, nullable=True)
    fayda_fan_id: Mapped[str] = mapped_column(String, nullable=True)
    link_foundational_id: Mapped[str] = mapped_column(String, nullable=True)
    farmer_name: Mapped[str] = mapped_column(String, nullable=True)
    search_text: Mapped[str] = mapped_column(String, nullable=True)
    record_name: Mapped[str] = mapped_column(String, nullable=True)

    def get_search_text_fields(self):
        return f"{self.farmer_name} {self.farmer_id}"

    def get_record_name_fields(self):
        return self.farmer_name


class LinkProjectionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False, autoflush=False)
        async with self.sessions.begin() as session:
            session.add_all([
                Farmer(internal_record_id="farmer-1", farmer_id="FR-000000000001",
                       fayda_fan_id="0000000000000001", record_status="ACTIVE",
                       last_approved_at="2026-12-01", last_approved_by="reviewer",
                       first_name="Abebe", last_name="Kebede"),
                Holding(internal_record_id="holding-1", farmer_uuid="farmer-1",
                        farmer_id="FR-000000000001"),
                Holding(internal_record_id="holding-2", farmer_uuid="farmer-2",
                        farmer_id="FR-000000000001"),
            ])

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def test_approved_farmer_becomes_the_parent_link(self):
        async with self.sessions.begin() as session:
            row = await session.get(Holding, "holding-1")
            self.assertEqual(await projection.refresh_domain_on_ingest(session, Farmer, row), 1)
            self.assertEqual(row.link_internal_record_id, "farmer-1")
            self.assertEqual(row.link_internal_record_id, row.farmer_uuid)
            # Nothing left to change on a second pass.
            self.assertEqual(await projection.refresh_domain_on_ingest(session, Farmer, row), 0)

    async def test_a_lost_link_is_restored(self):
        async with self.sessions.begin() as session:
            row = await session.get(Holding, "holding-1")
            await projection.refresh_domain_on_ingest(session, Farmer, row)
            row.link_internal_record_id = None
            self.assertEqual(await projection.refresh_domain_on_ingest(session, Farmer, row), 1)
            self.assertEqual(row.link_internal_record_id, "farmer-1")

    async def test_no_link_without_an_approved_farmer(self):
        with self.assertRaisesRegex(Error, "DEPENDENCY_REQUIRED"):
            async with self.sessions.begin() as session:
                await projection.refresh_domain_on_ingest(session, Farmer, await session.get(Holding, "holding-2"))
        async with self.sessions() as session:
            self.assertIsNone((await session.get(Holding, "holding-2")).link_internal_record_id)


def test_live_and_intake_livestock_models_carry_the_link_column():
    pytest.importorskip("openg2p_registry_core")
    models = importlib.import_module(PACKAGE + ".register_domain.models")
    for name in ("G2PRegisterLivestock", "G2PIntakeFormLivestock"):
        assert "link_internal_record_id" in getattr(models, name).__table__.columns, name
