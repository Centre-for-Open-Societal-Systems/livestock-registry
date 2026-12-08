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

link = importlib.import_module(PACKAGE + ".farmer_reference.link")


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
    functional_record_id: Mapped[str] = mapped_column(String)
    record_status: Mapped[str] = mapped_column(String)


class Holding(Base):
    """The live Livestock row: farmer_id plus the platform's parent link."""
    __tablename__ = "holdings"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    link_internal_record_id: Mapped[str] = mapped_column(String, nullable=True)
    farmer_id: Mapped[str] = mapped_column(String, nullable=True)


class LinkTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False, autoflush=False)
        async with self.sessions.begin() as session:
            session.add_all([
                Farmer(internal_record_id="farmer-1", functional_record_id="FR-000000000001", record_status="ACTIVE"),
                Farmer(internal_record_id="farmer-2", functional_record_id="FR-000000000002", record_status="ARCHIVED"),
                Farmer(internal_record_id="farmer-3", functional_record_id="FR-000000000003", record_status="ACTIVE"),
                Farmer(internal_record_id="farmer-4", functional_record_id="FR-000000000003", record_status="ACTIVE"),
                Holding(internal_record_id="h1", farmer_id="FR-000000000001"),
                Holding(internal_record_id="h2", farmer_id="FR-000000000002"),
                Holding(internal_record_id="h3", farmer_id="FR-000000000003"),
                Holding(internal_record_id="h4", farmer_id="FR-000000000009"),
                Holding(internal_record_id="h5", farmer_id=None),
            ])

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def linked(self, holding):
        async with self.sessions.begin() as session:
            row = await session.get(Holding, holding)
            changed = await link.link_local_farmer(session, Farmer, row)
            return changed, row.link_internal_record_id

    async def test_the_one_active_local_farmer_with_that_farmer_id_becomes_the_parent(self):
        self.assertEqual(await self.linked("h1"), (True, "farmer-1"))

    async def test_a_second_pass_changes_nothing(self):
        async with self.sessions.begin() as session:
            row = await session.get(Holding, "h1")
            self.assertTrue(await link.link_local_farmer(session, Farmer, row))
            self.assertFalse(await link.link_local_farmer(session, Farmer, row))

    async def test_a_farmer_only_in_the_farmer_registry_leaves_the_link_empty(self):
        self.assertEqual(await self.linked("h4"), (False, None))
        self.assertEqual(await self.linked("h5"), (False, None))

    async def test_an_inactive_or_ambiguous_local_farmer_is_never_chosen(self):
        self.assertEqual(await self.linked("h2"), (False, None))
        self.assertEqual(await self.linked("h3"), (False, None))


def test_live_and_intake_livestock_models_carry_the_link_column():
    pytest.importorskip("openg2p_registry_core")
    models = importlib.import_module(PACKAGE + ".register_domain.models")
    for name in ("G2PRegisterLivestock", "G2PIntakeFormLivestock"):
        assert "link_internal_record_id" in getattr(models, name).__table__.columns, name
