"""Audit log lines name the approver's role, and the table no longer shows the
always-empty Related Record column (G2R-731, E2E TC100)."""
import asyncio
import importlib
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("openg2p_registry_core")
jwt = pytest.importorskip("jwt")
pytest.importorskip("aiosqlite")

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402

PACKAGE = "openg2p_registry_livestock_extension"
audit_roles = importlib.import_module(PACKAGE + ".audit_roles")
awe_proxy = importlib.import_module(PACKAGE + ".awe_proxy")
snapshot = importlib.import_module(PACKAGE + ".register_domain.services.audit_snapshot")

META = Path(__file__).resolve().parents[2] / "livestock-extension" / "src" / PACKAGE / "meta_data" / "register-metadata"
AUDIT_SECTION = "livestock_audit_log_details_section_01"
CLIENT = "livestock-registry-staff-portal"


def token(**claims) -> str:
    return jwt.encode(claims, "test-only-key-of-at-least-32-bytes!", algorithm="HS256")


def test_the_role_is_the_staff_portal_client_role():
    value = token(preferred_username="nina.patel", sub="u-2",
                  resource_access={CLIENT: {"roles": ["Woreda Approver", "Field Officer"]},
                                   "account": {"roles": ["manage-account"]}},
                  realm_access={"roles": ["offline_access", "default-roles-staff"]})
    assert audit_roles.roles_from_token(value, CLIENT) == ("nina.patel", "u-2", "Field Officer, Woreda Approver")


def test_without_client_roles_the_realm_roles_keycloak_gives_everyone_are_left_out():
    value = token(preferred_username="admin", sub="u-1",
                  realm_access={"roles": ["offline_access", "uma_authorization", "default-roles-staff", "admin"]})
    assert audit_roles.roles_from_token(value, CLIENT) == ("admin", "u-1", "admin")
    assert audit_roles.roles_from_token(token(preferred_username="x"), CLIENT) == ("x", None, None)


def test_an_unreadable_token_gives_nothing():
    assert audit_roles.roles_from_token("not-a-token", CLIENT) == (None, None, None)


@pytest.fixture
def database(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite://")
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def create():
        async with engine.begin() as conn:
            await conn.run_sync(lambda sync: audit_roles.G2PAuditDecisionRole.__table__.create(sync))

    asyncio.run(create())
    monkeypatch.setattr(audit_roles, "get_async_session_maker", lambda: sessions)
    monkeypatch.setattr(audit_roles, "_staff_portal_client_id", lambda: CLIENT)
    yield
    asyncio.run(engine.dispose())


def test_the_recorded_role_is_found_for_the_approver_of_that_change_request(database):
    async def scenario():
        approver = token(preferred_username="nina.patel", sub="u-2", resource_access={CLIENT: {"roles": ["Region Approver"]}})
        await audit_roles.record_decision_roles("cr-1", approver)
        assert await audit_roles.decision_role("cr-1", "nina.patel") == "Region Approver"
        # AWE may name the approver by subject instead of user name.
        assert await audit_roles.decision_role("cr-1", "u-2") == "Region Approver"
        assert await audit_roles.decision_role("cr-1", "alex.carter") is None
        assert await audit_roles.decision_role("cr-2", "nina.patel") is None
        assert await audit_roles.decision_role("cr-1", None) is None

    asyncio.run(scenario())


def test_the_latest_decision_wins(database):
    async def scenario():
        await audit_roles.record_decision_roles("cr-1", token(preferred_username="admin", resource_access={CLIENT: {"roles": ["Field Officer"]}}))
        await asyncio.sleep(0.01)
        await audit_roles.record_decision_roles("cr-1", token(preferred_username="admin", resource_access={CLIENT: {"roles": ["Zone Approver"]}}))
        assert await audit_roles.decision_role("cr-1", "admin") == "Zone Approver"

    asyncio.run(scenario())


def test_a_database_failure_never_blocks_the_approval(monkeypatch):
    def broken():
        raise RuntimeError("database down")

    monkeypatch.setattr(audit_roles, "get_async_session_maker", broken)

    async def scenario():
        await audit_roles.record_decision_roles("cr-1", token(preferred_username="admin"))
        assert await audit_roles.decision_role("cr-1", "admin") is None

    asyncio.run(scenario())


def test_an_approve_decision_on_a_change_request_records_the_role_before_it_is_sent(monkeypatch):
    calls = []

    async def record(change_request_id, bearer):
        calls.append(("record", change_request_id, bearer))

    async def submit(self, payload, *, bearer_token):
        calls.append(("submit", payload.artifact_id, bearer_token))
        return {"ok": True}

    monkeypatch.setattr(audit_roles, "record_decision_roles", record)
    monkeypatch.setattr(awe_proxy.ScopedAweProxyControllerService, "_refuse_intake_without_farmer",
                        lambda self, submission_id: asyncio.sleep(0))
    monkeypatch.setattr(awe_proxy.G2PAweProxyControllerService, "submit_task_decision", submit)
    service = object.__new__(awe_proxy.ScopedAweProxyControllerService)

    def decide(action, artifact_type):
        payload = SimpleNamespace(action=action, artifact_type=artifact_type, artifact_id="cr-1")
        return asyncio.run(service.submit_task_decision(payload, bearer_token="t"))

    assert decide("approve", "registry.change_request") == {"ok": True}
    assert calls == [("record", "cr-1", "t"), ("submit", "cr-1", "t")]
    calls.clear()
    decide("reject", "registry.change_request")
    decide("approve", "registry.intake_form")
    assert calls == [("submit", "cr-1", "t"), ("submit", "cr-1", "t")]


def test_the_audit_line_carries_the_approvers_role(monkeypatch):
    added = []

    class AuditLog:
        def __init__(self, **values):
            added.append(values)

    class Register:
        __table__ = SimpleNamespace(columns={"vaccine_type": None})

    async def definition(_section_register_id, _session):
        return SimpleNamespace(register_mnemonic="Vaccination")

    async def rows(_change_request_id, _session):
        return [{"edit_action": "ADD", "vaccine_type": "LSD"}]

    asked = []

    async def role(change_request_id, approver):
        asked.append((change_request_id, approver))
        return "Woreda Approver"

    monkeypatch.setattr(snapshot, "_get_register_definition", definition)
    monkeypatch.setattr(snapshot, "_get_change_payload_rows", rows)
    monkeypatch.setattr(snapshot, "_models_module",
                        lambda: SimpleNamespace(G2PRegisterVaccination=Register, G2PRegisterAuditLog=AuditLog))
    monkeypatch.setattr(audit_roles, "decision_role", role)
    change_request = SimpleNamespace(change_request_id="cr-1", section_register_id="s", internal_record_id=None,
                                     approved_by="nina.patel", created_by="alex.carter")
    session = SimpleNamespace(add=lambda _line: None)
    asyncio.run(snapshot.write_audit_snapshot(change_request, session))
    assert asked == [("cr-1", "nina.patel")]
    assert [(line["user_name"], line["user_role"]) for line in added] == [("nina.patel", "Woreda Approver")]


@pytest.mark.parametrize("name", ["g2p_register_sections.sql", "patch_ls_audit_log_details_sync_ui_schema.sql"])
def test_the_audit_table_has_no_related_record_column_but_shows_the_role(name):
    line = next(line for line in (META / name).read_text(encoding="utf-8").splitlines()
                if '{"panels"' in line and (f"'{AUDIT_SECTION}'" in line or line.startswith("SET section_ui_schema")))
    schema = re.search(r"'(\{\"panels\".*\})'", line).group(1)
    keys = re.findall(r'"column-key": "([^"]+)"', schema)
    json.loads(schema)
    assert "res_record_id" not in keys
    assert "Related Record" not in schema
    assert {"res_model", "animal_id", "user_name", "user_role", "changes", "event_timestamp"} <= set(keys)
