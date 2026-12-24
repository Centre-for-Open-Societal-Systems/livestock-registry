"""Vaccination Status follows the animal's vaccination records (E2E TC43, TC45):
NONE with no vaccination on file, OVERDUE once the most recent vaccination's
next due date has passed, UP_TO_DATE otherwise."""
import importlib
import os
import re
import sys
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import pytest
from sqlalchemy import Date, DateTime, String, create_engine, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from seed_rows import sections, widgets

pytest.importorskip("aiosqlite")

PACKAGE = "openg2p_registry_livestock_extension"
service = importlib.import_module(PACKAGE + ".register_domain.services.vaccination_status_service")

ROOT = Path(__file__).resolve().parents[2]
TODAY = date(2026, 12, 4)


def test_status_from_the_latest_vaccination():
    derive = service.status_from_latest_vaccination
    assert derive(False, None, TODAY) == "NONE"
    assert derive(True, date(2026, 12, 3), TODAY) == "OVERDUE"
    assert derive(True, TODAY, TODAY) == "UP_TO_DATE"  # due today is not yet overdue
    assert derive(True, date(2027, 6, 1), TODAY) == "UP_TO_DATE"
    assert derive(True, None, TODAY) == "UP_TO_DATE"  # a vaccine with no schedule


def test_the_staff_form_shows_the_status_read_only_and_defaults_to_none():
    (column,) = [c for w in widgets(sections()["livestock_animal_details_section_01"])
                 for c in w.get("widget-data-columns", []) if c["column-key"] == "vaccination_status"]
    assert column["widget-readonly"] is True
    assert column["widget-data-default"] == "NONE"
    assert column["widget-required"] is False

def test_the_overdue_sweep_is_the_timer_left_and_runs_hourly(monkeypatch):
    monkeypatch.setitem(sys.modules, "openg2p_registry_extensions", importlib.import_module(PACKAGE))
    tasks = importlib.import_module(PACKAGE + ".tasks")
    assert tasks.DOMAIN_SCHEDULE["vaccination_overdue_sweep"] == 3600.0
    assert not [name for name in tasks.DOMAIN_SCHEDULE if "reminder" in name or "outbreak" in name]
    with patch.object(tasks, "flag_overdue_vaccinations") as sweep:
        tasks.vaccination_overdue_sweep()
    sweep.assert_called_once()


URL = os.environ.get("FARMER_TEST_DATABASE_URL", "")


@pytest.mark.skipif(not URL.startswith("postgresql"), reason="Requires disposable PostgreSQL")
def test_the_overdue_sweep_flags_only_animals_past_their_latest_due_date():
    url, schema = URL.replace("+asyncpg", "+psycopg2"), "overdue_test_" + uuid4().hex
    control = create_engine(url)
    with control.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    db = create_engine(url, connect_args={"options": f"-csearch_path={schema}"})
    try:
        with db.begin() as conn:
            conn.execute(text(
                "CREATE TABLE g2p_register_animals (ear_tag_id VARCHAR, secondary_identifier VARCHAR, "
                "link_internal_record_id VARCHAR, record_status VARCHAR, health_status VARCHAR, "
                "vaccination_status VARCHAR, search_text TEXT)"))
            conn.execute(text(
                "CREATE TABLE g2p_register_vaccinations (ear_tag_id VARCHAR, link_internal_record_id VARCHAR, "
                "next_due_date DATE, vaccination_date DATE, record_status VARCHAR, search_text TEXT)"))
            conn.execute(text(
                "INSERT INTO g2p_register_animals VALUES "
                "('late', NULL, 'h', 'ACTIVE', 'HEALTHY', 'UP_TO_DATE'), "
                "('redone', NULL, 'h', 'ACTIVE', 'HEALTHY', 'UP_TO_DATE'), "
                "('dead', NULL, 'h', 'ACTIVE', 'DECEASED', 'UP_TO_DATE')"))
            conn.execute(text(
                "INSERT INTO g2p_register_vaccinations VALUES "
                "('late', 'h', '2026-12-01', '2026-06-01', 'ACTIVE'), "
                "('redone', 'h', '2026-12-01', '2026-06-01', 'ACTIVE'), "
                "('redone', 'h', '2027-06-01', '2026-12-02', 'ACTIVE'), "
                "('dead', 'h', '2026-12-01', '2026-06-01', 'ACTIVE')"))
        assert service.flag_overdue_vaccinations(db, as_of=TODAY) == ["late"]
        assert service.flag_overdue_vaccinations(db, as_of=TODAY) == []
    finally:
        db.dispose()
        with control.begin() as conn:
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        control.dispose()


class Base(DeclarativeBase):
    pass


class Animal(Base):
    __tablename__ = "animals"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    link_internal_record_id: Mapped[str] = mapped_column(String)
    ear_tag_id: Mapped[str] = mapped_column(String, nullable=True)
    secondary_identifier: Mapped[str] = mapped_column(String, nullable=True)
    health_status: Mapped[str] = mapped_column(String, nullable=True)
    vaccination_status: Mapped[str] = mapped_column(String, nullable=True)


class Vaccination(Base):
    __tablename__ = "vaccinations"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    link_internal_record_id: Mapped[str] = mapped_column(String)
    ear_tag_id: Mapped[str] = mapped_column(String)
    vaccination_date: Mapped[date] = mapped_column(Date, nullable=True)
    next_due_date: Mapped[date] = mapped_column(Date, nullable=True)
    record_status: Mapped[str] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime(2026, 1, 1))


class SyncTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        self.ids = 0

    async def asyncTearDown(self):
        await self.engine.dispose()

    def vaccination(self, ear_tag, given, due, holding="holding-1", status="ACTIVE"):
        self.ids += 1
        return Vaccination(internal_record_id=f"v{self.ids}", link_internal_record_id=holding, ear_tag_id=ear_tag,
                           vaccination_date=given, next_due_date=due, record_status=status)

    async def sync(self, animal, *vaccinations):
        async with self.sessions.begin() as session:
            session.add_all([animal, *vaccinations])
            await session.flush()
            result = await service.sync_animal_vaccination_status(session, animal, Vaccination, as_of=TODAY)
        return result, animal.vaccination_status

    def cow(self, status="UP_TO_DATE", health="HEALTHY"):
        return Animal(internal_record_id="a1", link_internal_record_id="holding-1", ear_tag_id="ET0000000001",
                      health_status=health, vaccination_status=status)

    async def test_an_animal_with_no_vaccination_history_reads_none(self):
        self.assertEqual(await self.sync(self.cow("UP_TO_DATE")), ("NONE", "NONE"))

    async def test_a_backdated_vaccination_already_past_due_reads_overdue(self):
        late = self.vaccination("ET0000000001", date(2025, 1, 10), date(2025, 7, 10))
        self.assertEqual(await self.sync(self.cow("NONE"), late), ("OVERDUE", "OVERDUE"))

    async def test_a_vaccination_due_later_reads_up_to_date(self):
        current = self.vaccination("ET0000000001", date(2026, 11, 1), date(2027, 11, 1))
        self.assertEqual(await self.sync(self.cow("NONE"), current), ("UP_TO_DATE", "UP_TO_DATE"))

    async def test_only_the_most_recent_vaccination_counts(self):
        old = self.vaccination("ET0000000001", date(2025, 1, 10), date(2025, 7, 10))
        new = self.vaccination("ET0000000001", date(2026, 11, 1), date(2027, 5, 1))
        self.assertEqual(await self.sync(self.cow("OVERDUE"), old, new), ("UP_TO_DATE", "UP_TO_DATE"))

    async def test_a_flock_is_found_by_its_secondary_identifier(self):
        flock = Animal(internal_record_id="a2", link_internal_record_id="holding-1",
                       secondary_identifier="FLOCK-7", vaccination_status="NONE")
        late = self.vaccination("FLOCK-7", date(2025, 1, 10), date(2025, 3, 10))
        self.assertEqual(await self.sync(flock, late), ("OVERDUE", "OVERDUE"))

    async def test_another_holdings_or_an_inactive_vaccination_does_not_count(self):
        elsewhere = self.vaccination("ET0000000001", date(2026, 11, 1), date(2027, 11, 1), holding="holding-2")
        removed = self.vaccination("ET0000000001", date(2026, 11, 2), date(2027, 11, 2), status="INACTIVE")
        self.assertEqual(await self.sync(self.cow("UP_TO_DATE"), elsewhere, removed), ("NONE", "NONE"))

    async def test_a_deceased_animal_is_left_alone(self):
        self.assertEqual(await self.sync(self.cow("UP_TO_DATE", health="DECEASED")), (None, "UP_TO_DATE"))
