"""G2R-658 characterization: how a Livestock record is linked to its Farmer, and where the
copy on the record can differ from the linked Farmer.

These tests PIN CURRENT BEHAVIOUR. They are the safety net for the later change that reads the
farmer's details through the link instead of copying them. They change no production code, and a
failure here means behaviour moved: decide whether that was intended, then update the test in
the same change.

Kept apart from the Farmer ID format work (G2R-661): every fixture identifier is declared once
below, in the format that is valid today (FR- and twelve digits; sixteen-digit FAN), and no test
asserts how a Farmer ID is validated. When the Farmer ID format changes, only the constants
below change.

Terms used:
  link keys   farmer_uuid (the stable link), farmer_id, fayda_fan_id, fayda_fin, link_foundational_id
  mirrors     the eight farmer_* columns (projection.MIRRORED_PROFILE_FIELDS)
  name cache  farmer_name: a compatibility display/search cache of the linked Farmer's name. It
              feeds record_name and search_text and stays on the record.
"""
import ast
import datetime
import importlib
import os
import re
import unittest
from pathlib import Path
from types import SimpleNamespace

from sqlalchemy import Boolean, Date, String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
projection = importlib.import_module(PACKAGE + ".farmer_reference.projection")
FarmerReferenceError = importlib.import_module(PACKAGE + ".farmer_reference.profile").FarmerReferenceError
SOURCE = Path(__file__).resolve().parents[1] / "src/openg2p_registry_livestock_extension"

# --- Fixture identifiers (the only place a Farmer ID value is written) -----------------------
FARMER_ID = "FR-000000000001"
OTHER_FARMER_ID = "FR-000000000002"
FAN = "0000000000000001"
LOCAL_FARMER = "local-farmer-1"
OTHER_LOCAL_FARMER = "local-farmer-2"
ID_PAIR = {"farmer_id": FARMER_ID, "fayda_fan_id": FAN}

MIRRORS = projection.MIRRORED_PROFILE_FIELDS  # Farmer column -> record column


class Base(DeclarativeBase):
    pass


class Farmer(Base):
    """The approved local Farmer reference (the cache of the master Farmer Registry)."""
    __tablename__ = "farmers"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    farmer_id: Mapped[str] = mapped_column(String)
    fayda_fan_id: Mapped[str] = mapped_column(String)
    record_status: Mapped[str] = mapped_column(String)
    first_name: Mapped[str] = mapped_column(String, nullable=True)
    middle_name: Mapped[str] = mapped_column(String, nullable=True)
    last_name: Mapped[str] = mapped_column(String, nullable=True)
    gender: Mapped[str] = mapped_column(String, nullable=True)
    date_of_birth: Mapped[datetime.date] = mapped_column(Date, nullable=True)
    mobile_number: Mapped[str] = mapped_column(String, nullable=True)
    marital_status: Mapped[str] = mapped_column(String, nullable=True)
    education_level: Mapped[str] = mapped_column(String, nullable=True)
    language_spoken: Mapped[str] = mapped_column(String, nullable=True)
    disabled: Mapped[bool] = mapped_column(Boolean, nullable=True)
    disability_type: Mapped[str] = mapped_column(String, nullable=True)


class Record(Base):
    """A Livestock record: link keys, the name cache and the eight mirrors."""
    __tablename__ = "records"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    farmer_uuid: Mapped[str] = mapped_column(String, nullable=True)
    farmer_id: Mapped[str] = mapped_column(String, nullable=True)
    fayda_fan_id: Mapped[str] = mapped_column(String, nullable=True)
    link_foundational_id: Mapped[str] = mapped_column(String, nullable=True)
    farmer_reference_status: Mapped[str] = mapped_column(String, nullable=True)
    farmer_name: Mapped[str] = mapped_column(String, nullable=True)
    record_status: Mapped[str] = mapped_column(String)
    search_text: Mapped[str] = mapped_column(String, nullable=True)
    record_name: Mapped[str] = mapped_column(String, nullable=True)
    farmer_gender: Mapped[str] = mapped_column(String, nullable=True)
    farmer_date_of_birth: Mapped[datetime.date] = mapped_column(Date, nullable=True)
    farmer_mobile_number: Mapped[str] = mapped_column(String, nullable=True)
    farmer_marital_status: Mapped[str] = mapped_column(String, nullable=True)
    farmer_education_level: Mapped[str] = mapped_column(String, nullable=True)
    farmer_language_spoken: Mapped[str] = mapped_column(String, nullable=True)
    farmer_disabled: Mapped[bool] = mapped_column(Boolean, nullable=True)
    farmer_disability_type: Mapped[str] = mapped_column(String, nullable=True)

    def get_search_text_fields(self):
        return f"{self.farmer_name} {self.farmer_id}"

    def get_record_name_fields(self):
        return self.farmer_name


class FarmerWithApproval(Base):
    """Same table as Farmer plus the two approval columns the approved-dependency check reads."""
    __tablename__ = "approved_farmers"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    farmer_id: Mapped[str] = mapped_column(String)
    fayda_fan_id: Mapped[str] = mapped_column(String)
    record_status: Mapped[str] = mapped_column(String)
    last_approved_at: Mapped[str] = mapped_column(String, nullable=True)
    last_approved_by: Mapped[str] = mapped_column(String, nullable=True)


def make_farmer(**overrides):
    values = dict(internal_record_id=LOCAL_FARMER, record_status="ACTIVE", first_name="Abebe", middle_name="Bekele",
                  last_name="Kebede", gender="MALE", date_of_birth=datetime.date(1980, 5, 1),
                  mobile_number="+251911000001", marital_status="SINGLE", education_level="PRIMARY",
                  language_spoken="Amharic", disabled=False, disability_type=None, **ID_PAIR)
    values.update(overrides)
    return Farmer(**values)


def divergence(record, farmer):
    """Farmer column -> (record value, Farmer value) for every mirror whose value differs.

    A Farmer value of None or "" is not a difference: the copy never clears (see _mirror_profile),
    so the record keeps what it holds and that is the behaviour pinned below.
    """
    return {source: (getattr(record, target), getattr(farmer, source))
            for source, target in MIRRORS.items()
            if getattr(farmer, source) not in (None, "") and getattr(record, target) != getattr(farmer, source)}


def stale_after_clear(record, farmer):
    """Farmer column -> record value, where the Farmer has no value but the record still holds one."""
    return {source: getattr(record, target) for source, target in MIRRORS.items()
            if getattr(farmer, source) in (None, "") and getattr(record, target) not in (None, "")}


class LinkageAndDivergenceTests(unittest.IsolatedAsyncioTestCase):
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

    # ---- farmer_uuid is the link -------------------------------------------------------------

    async def test_link_keys_and_name_cache_are_copied_from_the_linked_farmer(self):
        await self.seed(make_farmer(), Record(internal_record_id="r1", farmer_uuid=LOCAL_FARMER, record_status="ACTIVE"))
        async with self.sessions.begin() as session:
            farmer, record = await session.get(Farmer, LOCAL_FARMER), await session.get(Record, "r1")
            self.assertEqual(projection._mirror(record, farmer), 1)
        self.assertEqual((record.farmer_id, record.fayda_fan_id, record.link_foundational_id),
                         (FARMER_ID, FAN, FAN))
        self.assertEqual(record.farmer_reference_status, "Farmer reference linked")
        # The name cache: the Farmer's first, middle and last name, joined.
        self.assertEqual(record.farmer_name, "Abebe Bekele Kebede")
        self.assertEqual((record.record_name, record.search_text),
                         ("Abebe Bekele Kebede", f"Abebe Bekele Kebede {FARMER_ID}"))

    async def test_a_record_linked_to_another_farmer_uuid_is_refused_not_relinked(self):
        await self.seed(make_farmer(), Record(internal_record_id="r1", farmer_uuid=OTHER_LOCAL_FARMER,
                                              record_status="ACTIVE", **ID_PAIR))
        async with self.sessions() as session:
            farmer, record = await session.get(Farmer, LOCAL_FARMER), await session.get(Record, "r1")
            with self.assertRaisesRegex(FarmerReferenceError, "FARMER_REFERENCE_LINK_MISMATCH"):
                projection._mirror(record, farmer)
        self.assertEqual(record.farmer_uuid, OTHER_LOCAL_FARMER)

    async def test_a_different_farmer_id_under_the_same_uuid_is_an_identity_mismatch(self):
        await self.seed(make_farmer(), Record(internal_record_id="r1", farmer_uuid=LOCAL_FARMER,
                                              record_status="ACTIVE", farmer_id=OTHER_FARMER_ID, fayda_fan_id=FAN))
        async with self.sessions() as session:
            farmer, record = await session.get(Farmer, LOCAL_FARMER), await session.get(Record, "r1")
            with self.assertRaisesRegex(FarmerReferenceError, "FARMER_REFERENCE_LINK_IDENTITY_MISMATCH"):
                projection._mirror(record, farmer)
        self.assertEqual(record.farmer_id, OTHER_FARMER_ID)

    async def test_the_link_is_the_uuid_never_a_matching_farmer_id_or_name(self):
        """Same Farmer ID and name on a record with no, or another, farmer_uuid is not found."""
        await self.seed(
            make_farmer(),
            Record(internal_record_id="linked", farmer_uuid=LOCAL_FARMER, record_status="ACTIVE", **ID_PAIR),
            Record(internal_record_id="unlinked", farmer_uuid=None, record_status="ACTIVE",
                   farmer_name="Abebe Bekele Kebede", **ID_PAIR),
            Record(internal_record_id="other", farmer_uuid=OTHER_LOCAL_FARMER, record_status="ACTIVE", **ID_PAIR),
        )
        async with self.sessions.begin() as session:
            farmer = await session.get(Farmer, LOCAL_FARMER)
            self.assertEqual(await projection.refresh_linked_records(session, farmer, Record), 1)
        async with self.sessions() as session:
            self.assertEqual((await session.get(Record, "linked")).farmer_gender, "MALE")
            for record_id in ("unlinked", "other"):
                row = await session.get(Record, record_id)
                self.assertIsNone(row.farmer_gender)
                self.assertIsNone(row.link_foundational_id)

    async def test_an_unapproved_or_inactive_farmer_cannot_be_the_link_target(self):
        cases = (("never-approved", "ACTIVE", None, None), ("inactive", "INACTIVE", "2026-11-01", "reviewer"))
        await self.seed(*(FarmerWithApproval(internal_record_id=key, record_status=status, last_approved_at=at,
                                             last_approved_by=by, **ID_PAIR) for key, status, at, by in cases))
        for key, *_ in cases:
            with self.subTest(farmer=key):
                async with self.sessions() as session:
                    with self.assertRaisesRegex(FarmerReferenceError, "APPROVED_DEPENDENCY_REQUIRED"):
                        await projection._approved_farmer(session, FarmerWithApproval, key)

    # ---- mirror versus linked Farmer: where they differ today --------------------------------

    async def test_in_sync_after_a_refresh_and_a_second_refresh_changes_nothing(self):
        await self.seed(make_farmer(), Record(internal_record_id="r1", farmer_uuid=LOCAL_FARMER,
                                              record_status="ACTIVE", **ID_PAIR))
        async with self.sessions.begin() as session:
            farmer, record = await session.get(Farmer, LOCAL_FARMER), await session.get(Record, "r1")
            self.assertEqual(await projection.refresh_linked_records(session, farmer, Record), 1)
            self.assertEqual(divergence(record, farmer), {})
            self.assertEqual(await projection.refresh_linked_records(session, farmer, Record), 0)

    async def test_a_farmer_change_leaves_the_record_stale_until_a_refresh_runs(self):
        """The drift this ticket exists to remove: nothing keeps the copy current on its own."""
        await self.seed(make_farmer(), Record(internal_record_id="r1", farmer_uuid=LOCAL_FARMER,
                                              record_status="ACTIVE", **ID_PAIR))
        async with self.sessions.begin() as session:
            await projection.refresh_linked_records(session, await session.get(Farmer, LOCAL_FARMER), Record)
        async with self.sessions.begin() as session:
            farmer, record = await session.get(Farmer, LOCAL_FARMER), await session.get(Record, "r1")
            farmer.marital_status, farmer.mobile_number = "MARRIED", "+251911000099"
            await session.flush()
            self.assertEqual(divergence(record, farmer), {
                "marital_status": ("SINGLE", "MARRIED"), "mobile_number": ("+251911000001", "+251911000099")})
            await projection.refresh_linked_records(session, farmer, Record)
            self.assertEqual(divergence(record, farmer), {})

    async def test_a_value_cleared_on_the_farmer_stays_on_the_record(self):
        await self.seed(make_farmer(), Record(internal_record_id="r1", farmer_uuid=LOCAL_FARMER,
                                              record_status="ACTIVE", **ID_PAIR))
        async with self.sessions.begin() as session:
            farmer, record = await session.get(Farmer, LOCAL_FARMER), await session.get(Record, "r1")
            await projection.refresh_linked_records(session, farmer, Record)
            farmer.education_level, farmer.mobile_number = None, ""
            await projection.refresh_linked_records(session, farmer, Record)
            self.assertEqual(stale_after_clear(record, farmer),
                             {"education_level": "PRIMARY", "mobile_number": "+251911000001"})

    async def test_drafts_inactive_records_and_a_mismatched_id_are_not_refreshed(self):
        await self.seed(
            make_farmer(),
            Record(internal_record_id="draft", farmer_uuid=LOCAL_FARMER, record_status="DRAFT", **ID_PAIR),
            Record(internal_record_id="inactive", farmer_uuid=LOCAL_FARMER, record_status="INACTIVE", **ID_PAIR),
            Record(internal_record_id="mismatch", farmer_uuid=LOCAL_FARMER, record_status="ACTIVE",
                   farmer_id=OTHER_FARMER_ID, fayda_fan_id=FAN),
        )
        async with self.sessions.begin() as session:
            farmer = await session.get(Farmer, LOCAL_FARMER)
            with self.assertLogs("oan-farmer-reference-projection", "WARNING"):
                self.assertEqual(await projection.refresh_linked_records(session, farmer, Record), 0)
        async with self.sessions() as session:
            farmer = await session.get(Farmer, LOCAL_FARMER)
            for record_id in ("draft", "inactive", "mismatch"):
                with self.subTest(record=record_id):
                    row = await session.get(Record, record_id)
                    # Every mirror the Farmer has a value for is still empty (disability_type is None).
                    self.assertEqual(set(divergence(row, farmer)), set(MIRRORS) - {"disability_type"})

    async def test_name_cache_follows_the_farmer_name_and_keeps_record_name_and_search_text(self):
        await self.seed(make_farmer(), Record(internal_record_id="r1", farmer_uuid=LOCAL_FARMER,
                                              record_status="ACTIVE", **ID_PAIR))
        async with self.sessions.begin() as session:
            farmer, record = await session.get(Farmer, LOCAL_FARMER), await session.get(Record, "r1")
            farmer.last_name = "Tadesse"
            await projection.refresh_linked_records(session, farmer, Record)
            self.assertEqual((record.farmer_name, record.record_name), ("Abebe Bekele Tadesse",) * 2)
            self.assertIn("Tadesse", record.search_text)

    async def test_fill_empty_profiles_fills_only_empty_columns_and_never_overwrites_a_divergent_one(self):
        await self.seed(
            make_farmer(),
            Record(internal_record_id="empty", farmer_uuid=LOCAL_FARMER, record_status="ACTIVE", **ID_PAIR),
            Record(internal_record_id="divergent", farmer_uuid=LOCAL_FARMER, record_status="ACTIVE",
                   farmer_marital_status="WIDOWED", **ID_PAIR),
        )
        # fill_empty_profiles filters on both rows being ACTIVE; the sqlite Farmer has the same column.
        filled = await projection.fill_empty_profiles(self.engine, "farmers", "records")
        self.assertEqual(filled, 7 + 6)  # seven empty farmer_* columns on one record, six on the other (the Farmer has no disability_type)
        async with self.sessions() as session:
            farmer = await session.get(Farmer, LOCAL_FARMER)
            empty, divergent = await session.get(Record, "empty"), await session.get(Record, "divergent")
            self.assertEqual(divergence(empty, farmer), {})
            self.assertEqual(divergent.farmer_marital_status, "WIDOWED")  # not overwritten
            self.assertEqual(divergence(divergent, farmer), {"marital_status": ("WIDOWED", "SINGLE")})
        self.assertEqual(await projection.fill_empty_profiles(self.engine, "farmers", "records"), 0)


# ---- source-level pins: model versus schema, and the name cache's consumers ----------------------

def _annotated_names(path: Path, class_name: str) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf8"))
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name)
    return {stmt.target.id for stmt in cls.body if isinstance(stmt, ast.AnnAssign)}


MODEL = SOURCE / "register_domain/models/livestock.py"
SCHEMA = SOURCE / "register_domain/schemas/livestock.py"
SERVICE = SOURCE / "register_domain/services/g2p_register_domain_service_livestock.py"


def test_every_mirror_target_is_a_column_on_the_livestock_record():
    assert set(MIRRORS.values()) <= _annotated_names(MODEL, "G2PLivestock")
    assert len(MIRRORS) == 8


def test_link_keys_are_columns_and_schema_fields():
    keys = {"farmer_uuid", "farmer_id", "fayda_fan_id", "fayda_fin", "farmer_name"}
    assert keys <= _annotated_names(MODEL, "G2PLivestock")
    assert keys <= _annotated_names(SCHEMA, "G2PSchemaLivestock")


def test_KNOWN_GAP_the_eight_mirrors_are_columns_but_not_schema_fields():
    """Pins a gap found while tracing G2R-658. The Farmer schema's own comment says a field missing
    from the schema is dropped by a native UPDATE; whether the API response also omits these is NOT
    verified here (needs the platform). When the schema gains them, this test must be updated."""
    missing = set(MIRRORS.values()) - _annotated_names(SCHEMA, "G2PSchemaLivestock")
    assert missing == set(MIRRORS.values())


def test_farmer_name_is_the_compatibility_cache_behind_record_name_and_search_text():
    source = SERVICE.read_text(encoding="utf8")
    search = re.search(r"def construct_search_text.*?keys = \[(.*?)\]", source, re.S).group(1)
    name = re.search(r"def construct_record_name.*?keys = \[(.*?)\]", source, re.S).group(1)
    assert '"farmer_name"' in search and '"farmer_id"' in search and '"fayda_fan_id"' in search
    assert [k.strip() for k in name.split(",") if k.strip()] == ['"farmer_name"']
    # The eight mirrors are display-only: none of them feeds search_text or record_name.
    assert not any(target in search or target in name for target in MIRRORS.values())


def test_the_only_metadata_reading_the_mirrors_is_the_farmer_tab_section():
    """The record's Farmer tab section reads the mirrors from the Livestock register's own columns
    (data-path <livestock register id>.farmer_*), not through farmer_uuid."""
    readers = []
    for path in sorted((SOURCE / "meta_data").rglob("*.sql")):
        body = path.read_text(encoding="utf8")
        if any(re.search(rf"\b{target}\b", body) for target in MIRRORS.values()):
            readers.append(path.name)
    assert readers == ["96_record_farmer_profile.sql"]


# ---- read-through contract: what the extension can and cannot enforce locally (G2R-658) ------------
# A linked-Farmer read-through must be permission- and consent-gated. These pins record that the
# extension has no such gate today, so mirrors stay. A test failing here means a gate was added:
# review it, then decide whether the mirrors can go (and update the test with that change).

def _package_python_sources():
    return [p for p in SOURCE.rglob("*.py") if "__pycache__" not in p.parts]


def test_KNOWN_GAP_the_only_custom_route_is_form_config_so_no_local_farmer_profile_read_exists():
    """The mirror columns reach the UI through the platform's generic record route, outside this
    package. The one custom route here serves species/vaccine configuration, not Farmer data, and
    is gated only by a staff session (@require_permissions({}))."""
    routes = {p.name: len(re.findall(r"add_api_route\(", p.read_text(encoding="utf8")))
              for p in _package_python_sources() if "add_api_route(" in p.read_text(encoding="utf8")}
    assert routes == {"g2p_form_config_controller.py": 1}
    gated = [p.name for p in _package_python_sources() if "require_permissions(" in p.read_text(encoding="utf8")]
    assert gated == ["g2p_form_config_controller.py"]


def test_KNOWN_GAP_consent_is_enforced_only_on_the_outbound_signed_lookup_never_on_a_local_read():
    """Consent objects are built for the DCI lookup that creates or updates the local Farmer. No
    read of the local Farmer cache, or of the record's mirrors, checks consent or a record permission."""
    mentions = {p.name for p in _package_python_sources()
                if re.search(r"consent_(jws|scopes|purpose)|ConsentObject", p.read_text(encoding="utf8"))}
    assert mentions == {"configuration.py", "lookup.py"}


def test_the_schema_migration_never_drops_columns_so_the_mirror_columns_persist():
    """Mapped-column migration is add-only; removing a model attribute leaves the physical column."""
    for name in ("schema_migration.py", "app.py"):
        body = (SOURCE / name).read_text(encoding="utf8")
        assert not re.search(r"DROP\s+COLUMN|drop_column", body, re.I), name
