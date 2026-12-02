"""G2R-658 steps 1-4 as synthetic tests: no production code is added or changed.

The report query and the fail-closed read helper below are TEST-SIDE PROTOTYPES. They pin the
contract a later production change must meet; they live here until the owner decides on the
read-through (role and consent), see the G2R-658 plan.

  1. Gen1 columns and behaviour are kept: no new mirror column, none removed, migration add-only.
  2. The canonical Farmer ID is compared only through profile.normalize_farmer_id, and the link
     is farmer_uuid, never a matching Farmer ID or name.
  3. A read-only report lists every mirror that differs from the linked Farmer, without writing.
  4. The read helper fails closed: no Farmer data unless the link, approval, ACTIVE state and
     Farmer ID all hold; incomplete lookup configuration raises instead of falling back.
Fixture identifiers are declared once, so a Farmer ID format change (G2R-661) edits them only.
"""
import ast
import datetime
import importlib
import os
import re
import unittest
from pathlib import Path
from unittest import mock

from sqlalchemy import Boolean, Date, String, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
projection = importlib.import_module(PACKAGE + ".farmer_reference.projection")
profile = importlib.import_module(PACKAGE + ".farmer_reference.profile")
configuration = importlib.import_module(PACKAGE + ".farmer_reference.configuration")
FarmerReferenceError = profile.FarmerReferenceError
SOURCE = Path(__file__).resolve().parents[1] / "src/openg2p_registry_livestock_extension"

FARMER_ID = "FR-000000000001"
OTHER_FARMER_ID = "FR-000000000002"
FAN = "0000000000000001"
UUID_1, UUID_2 = "local-farmer-1", "local-farmer-2"
MIRRORS = projection.MIRRORED_PROFILE_FIELDS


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
    gender: Mapped[str] = mapped_column(String, nullable=True)
    date_of_birth: Mapped[datetime.date] = mapped_column(Date, nullable=True)
    mobile_number: Mapped[str] = mapped_column(String, nullable=True)
    marital_status: Mapped[str] = mapped_column(String, nullable=True)
    education_level: Mapped[str] = mapped_column(String, nullable=True)
    language_spoken: Mapped[str] = mapped_column(String, nullable=True)
    disabled: Mapped[bool] = mapped_column(Boolean, nullable=True)
    disability_type: Mapped[str] = mapped_column(String, nullable=True)


class Record(Base):
    __tablename__ = "records"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    farmer_uuid: Mapped[str] = mapped_column(String, nullable=True)
    farmer_id: Mapped[str] = mapped_column(String, nullable=True)
    record_status: Mapped[str] = mapped_column(String)
    farmer_gender: Mapped[str] = mapped_column(String, nullable=True)
    farmer_date_of_birth: Mapped[datetime.date] = mapped_column(Date, nullable=True)
    farmer_mobile_number: Mapped[str] = mapped_column(String, nullable=True)
    farmer_marital_status: Mapped[str] = mapped_column(String, nullable=True)
    farmer_education_level: Mapped[str] = mapped_column(String, nullable=True)
    farmer_language_spoken: Mapped[str] = mapped_column(String, nullable=True)
    farmer_disabled: Mapped[bool] = mapped_column(Boolean, nullable=True)
    farmer_disability_type: Mapped[str] = mapped_column(String, nullable=True)


def farmer(key=UUID_1, /, **overrides):
    values = dict(internal_record_id=key, farmer_id=FARMER_ID, fayda_fan_id=FAN, record_status="ACTIVE",
                  last_approved_at="2026-11-01", last_approved_by="reviewer", gender="MALE",
                  date_of_birth=datetime.date(1980, 5, 1), mobile_number="+251911000001",
                  marital_status="SINGLE", education_level="PRIMARY", language_spoken="Amharic", disabled=False)
    values.update(overrides)
    return Farmer(**values)


def record(key="r1", /, **overrides):
    values = dict(internal_record_id=key, farmer_uuid=UUID_1, farmer_id=FARMER_ID, record_status="ACTIVE")
    values.update(overrides)
    return Record(**values)


def in_sync(**overrides):
    values = dict(farmer_gender="MALE", farmer_date_of_birth=datetime.date(1980, 5, 1),
                  farmer_mobile_number="+251911000001", farmer_marital_status="SINGLE",
                  farmer_education_level="PRIMARY", farmer_language_spoken="Amharic", farmer_disabled=False)
    values.update(overrides)
    return values


# ---- step 3: the read-only divergence report (test-side prototype) ---------------------------------

async def divergence_report(session):
    """(record id, Farmer column, record value, Farmer value, kind) for every mirror out of step.

    Join on farmer_uuid only, then require the same Farmer ID and ACTIVE on both sides, as the
    refresh does. kind is "differs" or "stale_after_clear" (the Farmer has no value; the copy
    never clears). Read-only: a single SELECT.
    """
    columns = ", ".join(f'r."{t}" AS t_{s}, f."{s}" AS s_{s}' for s, t in MIRRORS.items())
    rows = (await session.execute(text(
        f"SELECT r.internal_record_id AS rid, {columns} FROM records r JOIN farmers f "
        f"ON CAST(r.farmer_uuid AS TEXT) = CAST(f.internal_record_id AS TEXT) "
        f"AND r.farmer_id = f.farmer_id AND r.record_status = 'ACTIVE' AND f.record_status = 'ACTIVE' "
        f"ORDER BY r.internal_record_id"))).mappings().all()
    report = []
    for row in rows:
        for source in MIRRORS:
            mine, theirs = row[f"t_{source}"], row[f"s_{source}"]
            if theirs in (None, ""):
                if mine not in (None, ""):
                    report.append((row["rid"], source, mine, theirs, "stale_after_clear"))
            elif str(mine) != str(theirs) and mine != theirs:
                report.append((row["rid"], source, mine, theirs, "differs"))
    return report


# ---- step 4: the fail-closed read helper (test-side prototype) -------------------------------------

async def linked_farmer_values(session, rec):
    """The linked Farmer's mirrored fields, or FarmerReferenceError. Never the record's own copy.

    Reuses projection._approved_farmer (exists, ACTIVE, approved, identity valid) and compares the
    Farmer ID only through the canonical normalizer.
    """
    farmer_row = await projection._approved_farmer(session, Farmer, rec.farmer_uuid)
    if profile.normalize_farmer_id(rec.farmer_id) != profile.normalize_farmer_id(farmer_row.farmer_id):
        raise FarmerReferenceError("FARMER_REFERENCE_LINK_IDENTITY_MISMATCH")
    return {source: getattr(farmer_row, source) for source in MIRRORS}


class DbCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False, autoflush=False)

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def seed(self, *rows):
        async with self.sessions.begin() as session:
            session.add_all(rows)

    async def report(self):
        async with self.sessions() as session:
            return await divergence_report(session)


class DivergenceReportTests(DbCase):
    async def test_in_sync_records_produce_an_empty_report(self):
        await self.seed(farmer(), record(**in_sync()))
        self.assertEqual(await self.report(), [])

    async def test_a_farmer_change_is_reported_as_differs(self):
        await self.seed(farmer(marital_status="MARRIED"), record(**in_sync()))
        self.assertEqual(await self.report(), [("r1", "marital_status", "SINGLE", "MARRIED", "differs")])

    async def test_a_value_cleared_on_the_farmer_is_reported_as_stale(self):
        await self.seed(farmer(education_level=None), record(**in_sync()))
        self.assertEqual(await self.report(), [("r1", "education_level", "PRIMARY", None, "stale_after_clear")])

    async def test_an_empty_mirror_with_a_farmer_value_is_reported(self):
        await self.seed(farmer(), record(**in_sync(farmer_gender=None)))
        self.assertEqual(await self.report(), [("r1", "gender", None, "MALE", "differs")])

    async def test_drafts_inactive_records_mismatched_ids_and_inactive_farmers_are_excluded(self):
        await self.seed(
            farmer(), farmer(UUID_2, record_status="INACTIVE", farmer_id=OTHER_FARMER_ID),
            record("draft", record_status="DRAFT"), record("inactive", record_status="INACTIVE"),
            record("mismatch", farmer_id=OTHER_FARMER_ID),
            record("farmer-inactive", farmer_uuid=UUID_2, farmer_id=OTHER_FARMER_ID))
        self.assertEqual(await self.report(), [])

    async def test_a_matching_farmer_id_without_the_uuid_link_is_never_joined(self):
        await self.seed(farmer(), record("unlinked", farmer_uuid=None), record("other", farmer_uuid=UUID_2))
        self.assertEqual(await self.report(), [])

    async def test_the_report_writes_nothing(self):
        await self.seed(farmer(marital_status="MARRIED"), record(**in_sync()))
        await self.report()
        async with self.sessions() as session:
            self.assertEqual((await session.get(Record, "r1")).farmer_marital_status, "SINGLE")
            self.assertFalse(session.new or session.dirty)


class FailClosedReadTests(DbCase):
    async def read(self, rec_id="r1"):
        async with self.sessions() as session:
            return await linked_farmer_values(session, await session.get(Record, rec_id))

    async def assertRefused(self, code, rec_id="r1"):
        with self.assertRaisesRegex(FarmerReferenceError, code):
            await self.read(rec_id)

    async def test_a_valid_link_returns_the_farmers_values_not_the_records_copy(self):
        await self.seed(farmer(marital_status="MARRIED"), record(**in_sync()))  # the copy is stale
        values = await self.read()
        self.assertEqual(values["marital_status"], "MARRIED")
        self.assertEqual(set(values), set(MIRRORS))

    async def test_no_farmer_uuid_returns_nothing_even_with_matching_id_and_copy(self):
        await self.seed(farmer(), record(farmer_uuid=None, **in_sync()))
        await self.assertRefused("APPROVED_DEPENDENCY_REQUIRED")

    async def test_a_missing_farmer_returns_nothing(self):
        await self.seed(record(farmer_uuid="gone", **in_sync()))
        await self.assertRefused("APPROVED_DEPENDENCY_REQUIRED")

    async def test_an_unapproved_or_inactive_farmer_returns_nothing(self):
        await self.seed(farmer(UUID_1, last_approved_at=None), farmer(UUID_2, record_status="INACTIVE"),
                        record("a", **in_sync()), record("b", farmer_uuid=UUID_2, **in_sync()))
        await self.assertRefused("APPROVED_DEPENDENCY_REQUIRED", "a")
        await self.assertRefused("APPROVED_DEPENDENCY_REQUIRED", "b")

    async def test_a_farmer_id_that_differs_from_the_linked_farmer_returns_nothing(self):
        await self.seed(farmer(), record(farmer_id=OTHER_FARMER_ID, **in_sync()))
        await self.assertRefused("LINK_IDENTITY_MISMATCH")

    async def test_a_non_canonical_farmer_id_returns_nothing(self):
        await self.seed(farmer(), record(farmer_id="fr-1", **in_sync()))
        await self.assertRefused("INVALID_FARMER_ID")


class IncompleteLookupConfigurationTests(unittest.TestCase):
    def test_the_lookup_client_is_not_built_without_its_configuration(self):
        clean = {k: v for k, v in os.environ.items()
                 if not k.startswith(("REGISTRY_FARMER_REFERENCE_", "COSS_FARMER_"))}
        with mock.patch.dict(os.environ, clean, clear=True):
            with self.assertRaisesRegex(FarmerReferenceError, "LOOKUP_CONFIGURATION_REQUIRED"):
                configuration.configured_lookup()

    def test_the_legacy_enrichment_lookup_has_no_typed_demographic_fallback(self):
        body = (SOURCE / "register_domain/services/farmer_registry_enrichment.py").read_text(encoding="utf8")
        assert body.count("FARMER_REFERENCE_LIFECYCLE_NOT_AVAILABLE") == 2
        assert "httpx" not in body and "requests" not in body


# ---- steps 1 and 2: Gen1 columns kept, canonical ID, link keys -------------------------------------

def _annotated(path, class_name):
    tree = ast.parse(path.read_text(encoding="utf8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name)
    return {s.target.id for s in cls.body if isinstance(s, ast.AnnAssign)}


def test_gen1_mirror_columns_are_exactly_the_eight_and_all_stay_on_the_model():
    assert set(MIRRORS.values()) == {"farmer_gender", "farmer_date_of_birth", "farmer_mobile_number",
                                     "farmer_marital_status", "farmer_education_level",
                                     "farmer_language_spoken", "farmer_disabled", "farmer_disability_type"}
    model = _annotated(SOURCE / "register_domain/models/livestock.py", "G2PLivestock")
    assert set(MIRRORS.values()) <= model
    # No new farmer_* mirror: every farmer_* column is a mirror, a link key or the name cache.
    allowed = set(MIRRORS.values()) | {"farmer_uuid", "farmer_id", "farmer_name", "farmer_reference_status"}
    assert {c for c in model if c.startswith("farmer_")} <= allowed


def test_link_keys_and_the_name_cache_stay():
    model = _annotated(SOURCE / "register_domain/models/livestock.py", "G2PLivestock")
    assert {"farmer_uuid", "farmer_id", "fayda_fan_id", "fayda_fin", "farmer_name"} <= model


def test_the_migration_helpers_never_drop_columns():
    for name in ("schema_migration.py", "schema_compat.py"):
        path = SOURCE / name
        if path.exists():
            assert not re.search(r"DROP\s+COLUMN|drop_column", path.read_text(encoding="utf8"), re.I), name


def test_canonical_farmer_id_is_the_single_normalizer():
    assert profile.normalize_farmer_id(f" {FARMER_ID} ") == FARMER_ID
    for bad in ("", "FR-1", "fr-000000000001", "FR-00000000000a", None, 1):
        try:
            profile.normalize_farmer_id(bad)
        except FarmerReferenceError:
            continue
        raise AssertionError(f"accepted {bad!r}")
    # The projection compares IDs through it; no second FR- regex lives in projection.py.
    assert "normalize_farmer_id" in (SOURCE / "farmer_reference/projection.py").read_text(encoding="utf8")
    assert not re.search(r"FR-\[0-9\]|FR-\\d", (SOURCE / "farmer_reference/projection.py").read_text(encoding="utf8"))
