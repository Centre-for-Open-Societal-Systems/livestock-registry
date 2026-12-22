"""A farmer's Active or Inactive status follows the Farmer Registry, and an inactive farmer gets nothing new."""
import asyncio
import importlib
import sys
from datetime import datetime
from types import ModuleType, SimpleNamespace

import pytest
from seed_rows import rows
from sqlalchemy import column, table

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402
from openg2p_registry_core.schemas import ChangePayload, ChangeRequestRequestPayload  # noqa: E402

from openg2p_registry_livestock_extension import awe_proxy, service_bearer  # noqa: E402
from openg2p_registry_livestock_extension import pipeline_change_request as pipeline  # noqa: E402
from openg2p_registry_livestock_extension.ingestion_pipeline.enricher_services import (  # noqa: E402
    g2p_livestock_enricher_services as search,
)

FARMER = "FR-0000000001"
FARMER_REGISTER = "f9c6a359-9563-5a43-b0fe-6c7e452037a3"
LIVESTOCK_REGISTER = "997676d3-7008-59f9-b23e-613ad79bbb08"
IDENTITY = "livestock_farmer_identity_section_01"
STATUS = "livestock_farmer_record_header"


def run(coro):
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def models(monkeypatch):
    """The extension's register models under the platform's alias, as plain tables."""
    def model(name, *names):
        columns = {key: column(key) for key in names}
        source = table(name, *columns.values())
        return type(name, (), {"__clause_element__": classmethod(lambda cls: source), **columns})

    module = ModuleType("openg2p_registry_extensions.register_domain.models")
    module.G2PRegisterFarmer = model("farmers", "internal_record_id", "functional_record_id", "record_status")
    module.G2PRegisterLivestock = model(
        "livestock", "internal_record_id", "link_internal_record_id", "farmer_id", "record_status")
    for name in ("openg2p_registry_extensions", "openg2p_registry_extensions.register_domain"):
        monkeypatch.setitem(sys.modules, name, ModuleType(name))
    monkeypatch.setitem(sys.modules, module.__name__, module)
    return module


# ── The notice raises a change request on the record status section ─────────

class Session:
    def __init__(self, farmer=None, pending=None):
        self.farmer, self.pending = farmer, pending

    async def get(self, model, key):
        return self.farmer

    async def scalar(self, statement):
        return self.pending


def local_farmer_row(status):
    return SimpleNamespace(internal_record_id="f-1", record_status=status, farmer_id=FARMER, first_name="Abebe")


@pytest.fixture
def worker(monkeypatch):
    base_aware, _, base_worker, worker_class = pipeline._extensions()
    made, started = [], []

    async def create(self, payload, session, source_partner_id=None, created_by=None, change_request_source=None):
        made.append(payload)
        return SimpleNamespace(change_request_id=payload.section_id, source_partner_id=source_partner_id)

    async def start(change_request, *args, **kwargs):
        started.append(args[0].change_request_id)

    monkeypatch.setattr(base_worker, "create_change_request", create)
    monkeypatch.setattr(base_aware, "get_component", classmethod(lambda cls: SimpleNamespace(
        start_change_request_workflow=lambda session, cr, *a, **k: start(None, cr))))
    return SimpleNamespace(service=object.__new__(worker_class), made=made, started=started)


def notice(status, first_name="Abebe"):
    item = ChangePayload(edit_action="UPDATE", internal_record_id="f-1", functional_record_id=FARMER,
                         farmer_id=FARMER, first_name=first_name, record_status=status,
                         record_status_reason="Moved away" if status == "INACTIVE" else None)
    return ChangeRequestRequestPayload(
        register_id=FARMER_REGISTER, register_mnemonic="Farmer", tab_id="livestock_farmer_tab",
        section_id=IDENTITY, section_register_id=FARMER_REGISTER, internal_record_id="f-1",
        change_payload=[item])


def deliver(worker, payload, session):
    return run(worker.service.create_change_request(payload, session, "PARTNER_FARMER_REGISTRY", "system"))


def fields(payload):
    item, = payload.change_payload
    return item.model_dump(exclude_none=True)


@pytest.mark.parametrize("before,after", [("ACTIVE", "INACTIVE"), ("INACTIVE", "ACTIVE")])
def test_a_changed_status_is_asked_for_on_the_status_section_only(worker, before, after):
    result = deliver(worker, notice(after), Session(local_farmer_row(before)))
    request, = worker.made
    assert (request.section_id, request.tab_id, request.internal_record_id) == (STATUS, "livestock_farmer_tab", "f-1")
    assert fields(request)["record_status"] == after
    assert result.change_request_id == STATUS and worker.started == [STATUS]


def test_the_reason_is_carried(worker):
    deliver(worker, notice("INACTIVE"), Session(local_farmer_row("ACTIVE")))
    assert fields(worker.made[0])["record_status_reason"] == "Moved away"


def test_a_change_of_status_and_identity_raises_both_and_identity_carries_no_status(worker):
    result = deliver(worker, notice("INACTIVE", first_name="Abeba"), Session(local_farmer_row("ACTIVE")))
    assert [r.section_id for r in worker.made] == [IDENTITY, STATUS]
    assert "record_status" not in fields(worker.made[0]) and "record_status_reason" not in fields(worker.made[0])
    assert result.change_request_id == IDENTITY and worker.started == [IDENTITY, STATUS]


def test_the_same_status_again_raises_no_status_request(worker):
    deliver(worker, notice("INACTIVE"), Session(local_farmer_row("INACTIVE")))
    assert [r.section_id for r in worker.made] == [IDENTITY]


def test_a_second_notice_while_the_status_request_waits_raises_nothing(worker):
    pending = SimpleNamespace(change_request_id="waiting")
    result = deliver(worker, notice("INACTIVE"), Session(local_farmer_row("ACTIVE"), pending))
    assert worker.made == [] and result is pending


@pytest.mark.parametrize("farmer", [None, local_farmer_row("ARCHIVED")])
def test_an_unknown_or_archived_farmer_gets_no_status_request(worker, farmer):
    deliver(worker, notice("INACTIVE"), Session(farmer))
    assert [r.section_id for r in worker.made] == [IDENTITY]


def test_the_notice_template_carries_the_status():
    from jinja2 import Environment
    from pathlib import Path
    import json

    text = (Path(search.__file__).parents[2] / "templates" / "livestock_farmer_search_response_intake.j2").read_text()
    out = json.loads(Environment().from_string(text).render(expanded={"farmer_reference": {
        "farmer_id": FARMER, "record_status": "INACTIVE", "record_status_reason": "Moved away"}}))
    row, = out["ls_farmer_identity"]
    assert (row["record_status"], row["record_status_reason"]) == ("INACTIVE", "Moved away")


def test_the_status_section_has_the_identity_sections_approval_policy_and_its_tab():
    bound = {r["section_id"]: r for r in rows("g2p_registry_awe_policy_configurations") if r["section_id"]}
    assert bound[STATUS]["policy_key"] == bound[IDENTITY]["policy_key"]
    assert bound[STATUS]["context_field_names"] == bound[IDENTITY]["context_field_names"]
    assert [r["tab_id"] for r in rows("g2p_register_ui_tab_sections") if r["section_id"] == STATUS] \
        == ["livestock_farmer_tab"]


# ── A farmer who is not here ────────────────────────────────────────────────

def test_a_notice_for_an_inactive_farmer_who_is_not_here_goes_on_to_be_added():
    data = {"farmer_id": FARMER, "farmer_reference": {"farmer_id": FARMER, "record_status": "INACTIVE"}}
    assert search.G2PFarmerEnricherService().enrich(data, None) == data


def test_the_platform_adds_that_farmer_as_inactive(monkeypatch):
    """The template's record_status goes through the platform's intake save and its copy to the register."""
    monkeypatch.setitem(sys.modules, "openg2p_registry_extensions",
                        importlib.import_module("openg2p_registry_livestock_extension"))
    ingest = pytest.importorskip("openg2p_registry_celery_worker.tasks.intake_form_register_ingest_worker")
    from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService

    from openg2p_registry_livestock_extension.register_domain.models import G2PIntakeFormFarmer, G2PRegisterFarmer

    submission = SimpleNamespace(
        submission_id="s", application_reference="a", created_by="system", first_created_at=datetime(2026, 1, 1),
        last_updated_at=datetime(2026, 1, 1), approved_by="system", approved_at=datetime(2026, 1, 1))
    saved = object.__new__(G2PIntakeFormDataService)._build_intake_row_data(
        {"farmer_id": FARMER, "record_status": "INACTIVE"}, G2PIntakeFormFarmer, submission, "system")
    added = ingest._build_register_row_data(submission, G2PIntakeFormFarmer(**saved), G2PRegisterFarmer)
    assert added["record_status"] == "INACTIVE"


# ── Submit ──────────────────────────────────────────────────────────────────

@pytest.fixture
def submit(monkeypatch):
    finalized = []

    async def finalize(self, submission_id, session, finalized_by=None, **kwargs):
        finalized.append(submission_id)
        return "finalized"

    async def nothing(*args, **kwargs):
        return "service-token"

    monkeypatch.setattr(awe_proxy.RequiredFieldsMixin, "finalize_submission_with_session", finalize)
    monkeypatch.setattr(service_bearer, "service_bearer", nothing)
    monkeypatch.setattr(awe_proxy, "send_farmer_notice", nothing)
    monkeypatch.setenv("REGISTRY_FARMER_REFERENCE_DCI_URL", "http://farmer-registry/search")

    def go(local, registry=None, bearer=None):
        async def local_farmer(session, farmer_id):
            return local

        def search_farmer(farmer_id):
            if registry is None:
                raise search.FarmerSearchError("not found", absent=True)
            return {"record_status": registry}

        monkeypatch.setattr(awe_proxy, "local_farmer", local_farmer)
        monkeypatch.setattr(awe_proxy, "search_farmer", search_farmer)
        instance = object.__new__(awe_proxy.FarmerLinkIntakeService)

        async def linked(*args):
            return [SimpleNamespace(farmer_id=FARMER, fayda_fan_id=None, fayda_fin=None)]

        async def complete(*args):
            return None

        instance._linked_rows, instance.ensure_complete_on_finalize = linked, complete
        session = SimpleNamespace(flush=lambda: asyncio.sleep(0))
        return run(instance.finalize_submission_with_session("s", session, bearer_token=bearer))

    return SimpleNamespace(go=go, finalized=finalized)


# The web form submits with the user's token; ODK, file import and partner intakes are
# submitted by the worker with none. All four end in this one method.
@pytest.mark.parametrize("bearer", ["user-token", None], ids=["web", "odk-import-partner"])
@pytest.mark.parametrize("local,registry", [(("", "", "INACTIVE"), None), (None, "INACTIVE")],
                         ids=["inactive here", "inactive in the Farmer Registry"])
def test_submit_refuses_an_inactive_farmer(submit, bearer, local, registry):
    with pytest.raises(G2PRegistryException) as refused:
        submit.go(local, registry, bearer)
    assert "inactive in the Farmer Registry" in refused.value.message and submit.finalized == []


@pytest.mark.parametrize("local,registry", [(("", "", "ACTIVE"), None), (None, "ACTIVE"), (None, None)],
                         ids=["active here", "active there", "not found or unreachable"])
def test_submit_goes_on_for_other_farmers(submit, local, registry):
    assert submit.go(local, registry) == "finalized"


def test_approval_is_refused_for_an_inactive_farmer(monkeypatch):
    async def local_farmer(session, farmer_id):
        return "", "", "INACTIVE"

    monkeypatch.setattr(awe_proxy, "local_farmer", local_farmer)
    assert "inactive in the Farmer Registry" in run(awe_proxy.farmer_gate(None, FARMER))


def test_approval_is_refused_for_a_farmer_not_here_and_inactive_in_the_farmer_registry(monkeypatch):
    async def local_farmer(session, farmer_id):
        return None

    async def asked(farmer_id):
        raise AssertionError("an inactive farmer is not asked for")

    monkeypatch.setattr(awe_proxy, "local_farmer", local_farmer)
    monkeypatch.setattr(awe_proxy, "search_farmer", lambda farmer_id: {"record_status": "INACTIVE"})
    monkeypatch.setattr(awe_proxy, "send_farmer_notice", asked)
    monkeypatch.setenv("REGISTRY_FARMER_REFERENCE_DCI_URL", "http://farmer-registry/search")
    assert "inactive in the Farmer Registry" in run(awe_proxy.farmer_gate(None, FARMER))


# ── Records and events added to an existing Livestock record ────────────────

def check_change(monkeypatch, status, action, register="Livestock"):
    async def base(self, *args):
        return None

    async def local_farmer(session, farmer_id):
        return "", "", status

    monkeypatch.setattr(awe_proxy.G2PRegisterChangeRequestService, "validate_change_request_creation", base)
    monkeypatch.setattr(awe_proxy, "local_farmer", local_farmer)
    session = SimpleNamespace(get=lambda model, key: asyncio.sleep(0, SimpleNamespace(farmer_id=FARMER)))
    payload = SimpleNamespace(internal_record_id="l-1", change_payload=[SimpleNamespace(edit_action=action)])
    service = object.__new__(awe_proxy.GuardedChangeRequestService)
    run(service.validate_change_request_creation(
        payload, SimpleNamespace(register_mnemonic=register), None, None, session))


def test_nothing_is_added_to_an_inactive_farmers_record(monkeypatch):
    with pytest.raises(G2PRegistryException) as refused:
        check_change(monkeypatch, "INACTIVE", "ADD")
    assert "inactive in the Farmer Registry" in refused.value.message


@pytest.mark.parametrize("status,action,register", [
    ("ACTIVE", "ADD", "Livestock"), ("INACTIVE", "UPDATE", "Livestock"), ("INACTIVE", "ADD", "Farmer")])
def test_other_changes_are_left_alone(monkeypatch, status, action, register):
    check_change(monkeypatch, status, action, register)


# ── The farmer's existing records say so ────────────────────────────────────

@pytest.mark.parametrize("status,before,after", [
    ("INACTIVE", None, "Farmer inactive in the Farmer Registry"),
    ("ACTIVE", "Farmer inactive in the Farmer Registry", None),
    ("ACTIVE", "Manual note", "Manual note")])
def test_approving_the_status_marks_the_farmers_records(monkeypatch, status, before, after):
    from openg2p_registry_livestock_extension.register_domain.services import (
        g2p_register_domain_service_farmer as farmers,
    )

    record = SimpleNamespace(record_status_reason=before)
    farmer = SimpleNamespace(internal_record_id="f-1", functional_record_id=FARMER, record_status=status)
    results = [farmer, [record]]

    async def execute(statement):
        value = results.pop(0)
        return SimpleNamespace(scalar_one_or_none=lambda: value,
                               scalars=lambda: SimpleNamespace(all=lambda: value))

    async def sync(row):
        return None

    monkeypatch.setattr(farmers, "sync_admin_area", sync)
    change = SimpleNamespace(section_register_id=FARMER_REGISTER, section_id=STATUS, internal_record_id="f-1")
    run(object.__new__(farmers.G2PRegisterDomainServiceFarmer).post_approve(change, SimpleNamespace(execute=execute)))
    assert record.record_status_reason == after
