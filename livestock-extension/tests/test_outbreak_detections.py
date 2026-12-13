"""Every detected outbreak leaves a record and a log line, whether or not its
email goes out (G2R-699). Runs the real sweep on a disposable PostgreSQL schema."""
import os
from datetime import date, timedelta
from uuid import uuid4

import pytest

pytest.importorskip("openg2p_registry_core")
pytest.importorskip("psycopg2")

from sqlalchemy import create_engine, text  # noqa: E402

from openg2p_registry_livestock_extension.register_domain.services import outbreak_alert_service as alerts  # noqa: E402

URL = os.environ.get("FARMER_TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(not URL.startswith("postgresql"), reason="Requires disposable PostgreSQL")

TODAY = date(2026, 6, 20)
EMAIL_SETTINGS = ("OUTBREAK_ALERT_SMTP_HOST", "OUTBREAK_ALERT_SMTP_PORT", "OUTBREAK_ALERT_FROM_EMAIL",
                  "OUTBREAK_ALERT_FALLBACK_EMAILS", "OUTBREAK_ALERT_DISTRICT_EMAILS")


@pytest.fixture
def engine(monkeypatch):
    for name in EMAIL_SETTINGS:
        monkeypatch.delenv(name, raising=False)
    url = URL.replace("+asyncpg", "+psycopg2")
    schema = "outbreak_test_" + uuid4().hex
    control = create_engine(url)
    with control.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    db = create_engine(url, connect_args={"options": f"-csearch_path={schema}"})
    with db.begin() as conn:
        conn.execute(text("CREATE TABLE g2p_register_livestocks (internal_record_id VARCHAR PRIMARY KEY, "
                          "woreda VARCHAR, region VARCHAR, search_text TEXT)"))
        conn.execute(text("CREATE TABLE g2p_register_health_events (internal_record_id VARCHAR PRIMARY KEY, "
                          "link_internal_record_id VARCHAR, ear_tag_id VARCHAR, disease_type JSONB, "
                          "is_notifiable BOOLEAN, date_onset DATE, record_status VARCHAR, search_text TEXT)"))
        conn.execute(text("INSERT INTO g2p_register_livestocks VALUES ('farm-1', 'ET040706', 'ET04', 'farm-1')"))
    yield db
    db.dispose()
    with control.begin() as conn:
        conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    control.dispose()


def add_cases(db, count, disease="anthrax", onset=TODAY):
    with db.begin() as conn:
        for _ in range(count):
            conn.execute(text("INSERT INTO g2p_register_health_events VALUES "
                              "(:id, 'farm-1', :tag, CAST(:d AS JSONB), TRUE, :onset, 'ACTIVE', :tag)"),
                         {"id": uuid4().hex, "tag": "ET" + uuid4().hex[:10], "d": f'["{disease}"]', "onset": onset})


def detections(db):
    with db.connect() as conn:
        return [tuple(row) for row in conn.execute(text(
            "SELECT disease_type, district, region, case_count, email_status, recipients "
            "FROM g2p_outbreak_detections ORDER BY id"))]


def sweep(db):
    return alerts.check_and_alert_outbreaks(db, as_of=TODAY)


def test_an_outbreak_without_email_settings_is_recorded_and_logged_once(engine, caplog):
    add_cases(engine, 2)
    assert sweep(engine) == [] and detections(engine) == []  # two cases are not an outbreak

    add_cases(engine, 1)
    with caplog.at_level("WARNING", logger="g2p-outbreak-alert"):
        assert sweep(engine) == []
    assert detections(engine) == [("anthrax", "ET040706", "ET04", 3, "NO_RECIPIENTS", None)]
    assert any("Outbreak detected" in record.getMessage() and "ET040706" in record.getMessage()
               for record in caplog.records)

    sweep(engine)  # nothing new: no second record
    assert len(detections(engine)) == 1

    add_cases(engine, 1)  # the outbreak grows: recorded again
    sweep(engine)
    assert [row[3] for row in detections(engine)] == [3, 4]


def test_a_missing_mail_relay_is_named(engine, monkeypatch):
    monkeypatch.setenv("OUTBREAK_ALERT_FALLBACK_EMAILS", "vet@example.org")
    add_cases(engine, 3)
    sweep(engine)
    assert detections(engine)[0][4] == "EMAIL_NOT_CONFIGURED"


def test_a_retried_email_marks_the_detection_sent(engine, monkeypatch):
    add_cases(engine, 3)
    sweep(engine)
    assert detections(engine)[0][4] == "NO_RECIPIENTS"

    sent = []

    class SMTP:
        def __init__(self, host, port, timeout):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def starttls(self):
            pass

        def sendmail(self, sender, recipients, message):
            sent.append(recipients)

    monkeypatch.setattr(alerts.smtplib, "SMTP", SMTP)
    for name, value in (("OUTBREAK_ALERT_SMTP_HOST", "relay"), ("OUTBREAK_ALERT_SMTP_PORT", "25"),
                        ("OUTBREAK_ALERT_FROM_EMAIL", "registry@example.org"),
                        ("OUTBREAK_ALERT_FALLBACK_EMAILS", "vet@example.org")):
        monkeypatch.setenv(name, value)

    assert len(sweep(engine)) == 1
    assert sent == [["vet@example.org"]]
    assert detections(engine) == [("anthrax", "ET040706", "ET04", 3, "SENT", "vet@example.org")]
    assert sweep(engine) == [] and len(sent) == 1  # sent once


def test_cases_outside_the_window_or_of_another_disease_do_not_count(engine):
    add_cases(engine, 2, onset=TODAY - timedelta(days=30))
    add_cases(engine, 2)
    add_cases(engine, 1, disease="fmd")
    sweep(engine)
    assert detections(engine) == []


@pytest.mark.parametrize("port", ["smtp", "0", "70000"])
def test_an_invalid_smtp_port_keeps_the_detection_and_finishes_the_sweep(engine, monkeypatch, port):
    # Review of #289: a configured recipient and host with a nonnumeric port raised ValueError and lost it.
    for name, value in (("OUTBREAK_ALERT_SMTP_HOST", "relay"), ("OUTBREAK_ALERT_SMTP_PORT", port),
                        ("OUTBREAK_ALERT_FROM_EMAIL", "registry@example.org"),
                        ("OUTBREAK_ALERT_FALLBACK_EMAILS", "vet@example.org")):
        monkeypatch.setenv(name, value)
    add_cases(engine, 3)
    assert sweep(engine) == []
    assert detections(engine) == [("anthrax", "ET040706", "ET04", 3, "EMAIL_NOT_CONFIGURED", "vet@example.org")]


def test_any_email_error_keeps_the_detection_and_the_next_outbreak_is_still_handled(engine, monkeypatch):
    def broken(cluster, recipients):
        raise RuntimeError("unexpected")

    monkeypatch.setattr(alerts, "_send_alert_email", broken)
    add_cases(engine, 3)
    add_cases(engine, 3, disease="fmd")
    assert sweep(engine) == []
    assert sorted((row[0], row[4]) for row in detections(engine)) == [("anthrax", "FAILED"), ("fmd", "FAILED")]


def test_the_detection_is_saved_before_the_email_is_tried(engine, monkeypatch):
    seen = []

    def send(cluster, recipients):
        seen.append(detections(engine))
        return alerts.EMAIL_NO_RECIPIENTS

    monkeypatch.setattr(alerts, "_send_alert_email", send)
    add_cases(engine, 3)
    sweep(engine)
    assert seen == [[("anthrax", "ET040706", "ET04", 3, "PENDING", None)]]
    assert detections(engine)[0][4] == "NO_RECIPIENTS"
