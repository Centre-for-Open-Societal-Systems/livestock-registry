"""Vaccination Status follows the animal's vaccination records (E2E TC43, TC45):
NONE with no vaccination on file, OVERDUE once the most recent vaccination's
next due date has passed, UP_TO_DATE otherwise."""
import importlib
import re
import unittest
from datetime import date, datetime
from pathlib import Path

import pytest
from sqlalchemy import Date, DateTime, String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

pytest.importorskip("aiosqlite")

PACKAGE = "openg2p_registry_livestock_extension"
service = importlib.import_module(PACKAGE + ".register_domain.services.vaccination_status_service")

ROOT = Path(__file__).resolve().parents[2]
META = ROOT / "livestock-extension" / "src" / PACKAGE / "meta_data" / "register-metadata"
TODAY = date(2026, 12, 4)


def test_status_from_the_latest_vaccination():
    derive = service.status_from_latest_vaccination
    assert derive(False, None, TODAY) == "NONE"
    assert derive(True, date(2026, 12, 3), TODAY) == "OVERDUE"
    assert derive(True, TODAY, TODAY) == "UP_TO_DATE"  # due today is not yet overdue
    assert derive(True, date(2027, 6, 1), TODAY) == "UP_TO_DATE"
    assert derive(True, None, TODAY) == "UP_TO_DATE"  # a vaccine with no schedule


def test_the_staff_form_shows_the_status_read_only_and_defaults_to_none():
    for name in ("g2p_register_sections.sql", "patch_ls_animal_details_sync_ui_schema.sql"):
        sql = (META / name).read_text(encoding="utf-8")
        widgets = re.findall(r'\{"widget": "select", "column-key": "vaccination_status"[^\]]*?"widget-required": (?:true|false)\}', sql)
        assert len(widgets) == 1, name
        assert '"widget-readonly": true' in widgets[0], name
        assert '"widget-data-default": "NONE"' in widgets[0], name
        assert '"widget-required": false' in widgets[0], name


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
