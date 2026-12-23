"""Notifiable-disease outbreak alert.

3+ notifiable-disease cases of the *same* disease, in the *same* district
(woreda), within a rolling 14-day window -> automatic alert email to the
district/regional vet officers. Mirrors gen1's
`g2p.livestock.health.event._check_outbreak()` /
`mail_template_outbreak_alert` (g2p_livestock_registry/models/livestock_event.py),
re-implemented for gen2's headless FastAPI/Celery stack, which has no
mail.thread/mail.template and no per-district vet-officer directory.

Kept as plain, directly-callable functions (not celery-task-shaped) for the
same reason audit_retention_service is: callable from the scheduled
celery-beat task (see ../../tasks/outbreak_alert_beat_producer.py) for the
real, periodic sweep, and callable directly (sync, no celery/broker needed)
to test the exact same detection+email logic on demand.

Detection runs as a periodic sweep over the trailing window rather than a
per-record trigger (unlike gen1's `create()` override) because this domain
service's `validate_domain_attributes` hook only fires on the intake-form
save path, not on every path a record can reach the register table (bulk
import, sync) — a sweep also catches a backdated/edited onset date a
create-time check would miss. A small tracking table
(`g2p_outbreak_alerts_sent`, created here directly with `CREATE TABLE IF NOT
EXISTS` rather than relying on SQLAlchemy `create_all()` — new tables do not
reliably auto-create on this stack) records the case count last alerted for
each (disease_type, district) cluster, so re-running the sweep only re-emails
once a cluster has grown past what was already alerted inside the current
window; an alert older than the window does not suppress a new outbreak.

Every detected outbreak is also kept in `g2p_outbreak_detections` and logged
as a warning, whether or not the email goes out (G2R-699): one row per new or
grown cluster, with the email's outcome (SENT, NO_RECIPIENTS,
EMAIL_NOT_CONFIGURED, FAILED). The detection is written first, as PENDING,
before the email is tried, then given the outcome; a retry that succeeds sets
SENT. An email problem, a bad setting included, never stops the sweep. Without
it a deployment with no mail relay detected outbreaks and left no trace.

Recipients: gen1 resolved "Woreda Approver" / "Regional Vet Officer" by
matching `res.users` against the record's woreda/region. Gen2 has no
equivalent per-district contact directory yet, so recipients come from env
config instead — see `_resolve_recipients` — swap that for a real
per-woreda/region vet-officer lookup once one exists.
"""

import logging
import os
import smtplib
from datetime import date, timedelta
from email.mime.text import MIMEText

from sqlalchemy import text
from sqlalchemy.engine import Engine

from .local_date import local_today
from .plain_text import plain_code_text

_logger = logging.getLogger("g2p-outbreak-alert")

DEFAULT_WINDOW_DAYS = 14
DEFAULT_THRESHOLD = 3

_TRACKING_TABLE_DDL = """
CREATE TABLE IF NOT EXISTS g2p_outbreak_alerts_sent (
    id SERIAL PRIMARY KEY,
    disease_type VARCHAR NOT NULL,
    district VARCHAR NOT NULL,
    case_count INTEGER NOT NULL,
    window_start DATE NOT NULL,
    alerted_at TIMESTAMP NOT NULL DEFAULT now(),
    recipients TEXT,
    UNIQUE (disease_type, district)
)
"""

_DETECTIONS_TABLE_DDL = """
CREATE TABLE IF NOT EXISTS g2p_outbreak_detections (
    id SERIAL PRIMARY KEY,
    disease_type VARCHAR NOT NULL,
    district VARCHAR NOT NULL,
    region VARCHAR,
    case_count INTEGER NOT NULL,
    window_start DATE NOT NULL,
    most_recent_onset DATE,
    most_recent_ear_tag VARCHAR,
    detected_at TIMESTAMP NOT NULL DEFAULT now(),
    email_status VARCHAR NOT NULL,
    recipients TEXT
)
"""
_DETECTIONS_INDEX_DDL = (
    "CREATE INDEX IF NOT EXISTS ix_g2p_outbreak_detections_cluster "
    "ON g2p_outbreak_detections (disease_type, district, detected_at)"
)

# What happened to a detected outbreak's email. PENDING is written before the
# email is tried, so a detection is kept whatever happens to the email.
EMAIL_PENDING = "PENDING"
EMAIL_SENT = "SENT"
EMAIL_NO_RECIPIENTS = "NO_RECIPIENTS"
EMAIL_NOT_CONFIGURED = "EMAIL_NOT_CONFIGURED"
EMAIL_FAILED = "FAILED"


def ensure_tracking_table(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(text(_TRACKING_TABLE_DDL))
        conn.execute(text(_DETECTIONS_TABLE_DDL))
        conn.execute(text(_DETECTIONS_INDEX_DDL))


def detect_outbreak_clusters(
    engine: Engine,
    window_days: int = DEFAULT_WINDOW_DAYS,
    threshold: int = DEFAULT_THRESHOLD,
    as_of: date | None = None,
) -> list[dict]:
    """Every (disease_type, district) cluster with >= `threshold` notifiable
    cases whose date_onset falls in the trailing `window_days` days up to
    `as_of` (defaults to today). `district` is the livestock holding's
    woreda, joined in via `health_event.link_internal_record_id ->
    livestock.internal_record_id` (health events carry no admin-area
    columns of their own — see register_domain/models/admin_area.py).
    """
    as_of = as_of or local_today()
    window_start = as_of - timedelta(days=window_days)

    query = text("""
        SELECT
            d.code AS disease_type,
            ls.woreda AS district,
            ls.region AS region,
            COUNT(*) AS case_count,
            MAX(he.date_onset) AS most_recent_onset,
            (ARRAY_AGG(he.ear_tag_id ORDER BY he.date_onset DESC))[1] AS most_recent_ear_tag
        FROM g2p_register_health_events he
        JOIN g2p_register_livestocks ls
            ON ls.internal_record_id = he.link_internal_record_id
        -- disease_type is a list of codes: a case counts once for each disease named
        CROSS JOIN LATERAL jsonb_array_elements_text(
            CASE jsonb_typeof(he.disease_type)
                WHEN 'array' THEN he.disease_type
                WHEN 'string' THEN jsonb_build_array(he.disease_type #>> '{}')
                ELSE '[]'::jsonb END) AS d(code)
        WHERE he.is_notifiable IS TRUE
          AND d.code <> ''
          AND he.date_onset >= :window_start
          AND he.date_onset <= :as_of
          AND he.record_status = 'ACTIVE'
          AND ls.woreda IS NOT NULL AND ls.woreda <> ''
        GROUP BY d.code, ls.woreda, ls.region
        HAVING COUNT(*) >= :threshold
        ORDER BY case_count DESC
    """)

    with engine.connect() as conn:
        rows = conn.execute(
            query,
            {"window_start": window_start, "as_of": as_of, "threshold": threshold},
        ).mappings().all()

    return [
        {
            "disease_type": row["disease_type"],
            "district": row["district"],
            "region": row["region"],
            "case_count": row["case_count"],
            "window_start": window_start,
            "most_recent_onset": row["most_recent_onset"],
            "most_recent_ear_tag": row["most_recent_ear_tag"],
        }
        for row in rows
    ]


def _already_alerted(
    engine: Engine, disease_type: str, district: str, case_count: int, window_start: date,
) -> bool:
    """True when this cluster was already reported: an alert for the same
    disease and district was sent inside the current window, for at least
    as many cases.

    An alert older than the window belongs to an earlier outbreak whose cases
    have all left the window, so it says nothing about this one. Comparing
    counts alone (as before) kept a large old outbreak suppressing every later
    one: after 10 cases alerted in January, a new 3-case cluster in June was
    skipped because 10 >= 3. Gen1 checked every new case against the last 14
    days and would have alerted.
    """
    with engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT case_count, alerted_at FROM g2p_outbreak_alerts_sent "
                "WHERE disease_type = :d AND district = :w"
            ),
            {"d": disease_type, "w": district},
        ).first()
    return _covers(row, case_count, window_start)


def _covers(row, case_count: int, window_start: date) -> bool:
    """A stored (case_count, at) covers this cluster when it is from inside the
    current window and counted at least as many cases."""
    if row is None:
        return False
    last_count, at = row[0], row[1]
    if at is None or at.date() < window_start:
        return False
    return last_count >= case_count


def _already_detected(
    engine: Engine, disease_type: str, district: str, case_count: int, window_start: date,
) -> bool:
    """True when this cluster is already in g2p_outbreak_detections: the same
    rule as _already_alerted, against the latest detection of the cluster."""
    with engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT case_count, detected_at FROM g2p_outbreak_detections "
                "WHERE disease_type = :d AND district = :w "
                "ORDER BY detected_at DESC, id DESC LIMIT 1"
            ),
            {"d": disease_type, "w": district},
        ).first()
    return _covers(row, case_count, window_start)


def _record_detection(engine: Engine, cluster: dict, email_status: str, recipients: list[str]) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO g2p_outbreak_detections
                    (disease_type, district, region, case_count, window_start,
                     most_recent_onset, most_recent_ear_tag, email_status, recipients)
                VALUES (:d, :w, :rg, :c, :ws, :mo, :et, :st, :r)
            """),
            {"d": cluster["disease_type"], "w": cluster["district"], "rg": cluster.get("region"),
             "c": cluster["case_count"], "ws": cluster["window_start"],
             "mo": cluster.get("most_recent_onset"), "et": cluster.get("most_recent_ear_tag"),
             "st": email_status, "r": ",".join(recipients) or None},
        )


def _set_detection_email(engine: Engine, cluster: dict, email_status: str, recipients: list[str]) -> None:
    """The email outcome on the cluster's latest detection."""
    with engine.begin() as conn:
        conn.execute(
            text("""
                UPDATE g2p_outbreak_detections SET email_status = :st, recipients = :r
                WHERE id = (SELECT id FROM g2p_outbreak_detections
                            WHERE disease_type = :d AND district = :w
                            ORDER BY detected_at DESC, id DESC LIMIT 1)
            """),
            {"st": email_status, "r": ",".join(recipients) or None,
             "d": cluster["disease_type"], "w": cluster["district"]},
        )


def _record_alert(
    engine: Engine, disease_type: str, district: str, case_count: int,
    window_start: date, recipients: list[str],
) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO g2p_outbreak_alerts_sent
                    (disease_type, district, case_count, window_start, recipients)
                VALUES (:d, :w, :c, :ws, :r)
                ON CONFLICT (disease_type, district) DO UPDATE
                    SET case_count = EXCLUDED.case_count,
                        window_start = EXCLUDED.window_start,
                        alerted_at = now(),
                        recipients = EXCLUDED.recipients
            """),
            {"d": disease_type, "w": district, "c": case_count, "ws": window_start,
             "r": ",".join(recipients)},
        )


def _resolve_recipients(district: str) -> list[str]:
    """District/regional vet officer email(s) for `district`.

    No per-district vet-officer directory exists yet in gen2 (gen1's
    region-scoped `res.users` lookup has no equivalent here), so recipients
    come from env config:
      - OUTBREAK_ALERT_DISTRICT_EMAILS: optional per-district overrides,
        "<district>:<email>[|<email>...];<district>:<email>...", e.g.
        "Ada'a:vet.adaa@moa.gov.et|regional.oromia@moa.gov.et"
      - OUTBREAK_ALERT_FALLBACK_EMAILS: comma-separated list used whenever no
        district-specific entry matches.
    """
    fallback = [e.strip() for e in os.getenv("OUTBREAK_ALERT_FALLBACK_EMAILS", "").split(",") if e.strip()]
    mapping_raw = os.getenv("OUTBREAK_ALERT_DISTRICT_EMAILS", "")
    for entry in mapping_raw.split(";"):
        entry = entry.strip()
        if not entry or ":" not in entry:
            continue
        name, emails = entry.split(":", 1)
        if name.strip().lower() == district.strip().lower():
            specific = [e.strip() for e in emails.split("|") if e.strip()]
            return specific or fallback
    return fallback


def _send_alert_email(cluster: dict, recipients: list[str]) -> str:
    """Send the alert; the outcome is one of the EMAIL_* values."""
    if not recipients:
        _logger.warning(
            "Outbreak alert for %s in %s (%d cases) has no configured recipients — "
            "set OUTBREAK_ALERT_DISTRICT_EMAILS or OUTBREAK_ALERT_FALLBACK_EMAILS.",
            cluster["disease_type"], cluster["district"], cluster["case_count"],
        )
        return EMAIL_NO_RECIPIENTS

    host = os.getenv("OUTBREAK_ALERT_SMTP_HOST")
    if not host:
        _logger.warning("OUTBREAK_ALERT_SMTP_HOST not set — outbreak alert email not sent.")
        return EMAIL_NOT_CONFIGURED

    # No built-in relay settings: port and sender come from the deployment (Helm). TLS is on unless
    # it is explicitly turned off.
    raw_port, sender = os.getenv("OUTBREAK_ALERT_SMTP_PORT"), os.getenv("OUTBREAK_ALERT_FROM_EMAIL")
    if not raw_port or not sender:
        _logger.warning("OUTBREAK_ALERT_SMTP_PORT and OUTBREAK_ALERT_FROM_EMAIL must be set — email not sent.")
        return EMAIL_NOT_CONFIGURED
    try:
        port = int(raw_port)
    except ValueError:
        port = 0
    if not 0 < port < 65536:
        _logger.warning("OUTBREAK_ALERT_SMTP_PORT %r is not a port number — email not sent.", raw_port)
        return EMAIL_NOT_CONFIGURED
    username = os.getenv("OUTBREAK_ALERT_SMTP_USERNAME")
    password = os.getenv("OUTBREAK_ALERT_SMTP_PASSWORD")
    use_tls = os.getenv("OUTBREAK_ALERT_SMTP_USE_TLS", "true").lower() != "false"

    disease = plain_code_text(cluster["disease_type"])
    subject = f"⚠ Possible outbreak: {disease} in {cluster['district']}"
    body = (
        f"{cluster['case_count']} notifiable disease cases of {disease} "
        f"have been recorded in {cluster['district']}"
        + (f", {cluster['region']}" if cluster.get("region") else "")
        + f" within the last {DEFAULT_WINDOW_DAYS} days (since {cluster['window_start']}).\n\n"
        f"Most recent case: ear tag {cluster.get('most_recent_ear_tag') or '-'} "
        f"on {cluster.get('most_recent_onset')}.\n\n"
        "This may indicate a disease outbreak and needs review.\n\n"
        "This is an automated alert from the Livestock Registry."
    )
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)

    try:
        with smtplib.SMTP(host, port, timeout=10) as smtp:
            if use_tls:
                smtp.starttls()
            if username and password:
                smtp.login(username, password)
            smtp.sendmail(sender, recipients, msg.as_string())
    except Exception:
        _logger.exception(
            "Failed to send outbreak alert email for %s in %s",
            cluster["disease_type"], cluster["district"],
        )
        return EMAIL_FAILED

    _logger.info(
        "Outbreak alert sent: %s in %s (%d cases) -> %s",
        cluster["disease_type"], cluster["district"], cluster["case_count"], recipients,
    )
    return EMAIL_SENT


def check_and_alert_outbreaks(
    engine: Engine,
    window_days: int = DEFAULT_WINDOW_DAYS,
    threshold: int = DEFAULT_THRESHOLD,
    as_of: date | None = None,
) -> list[dict]:
    """Run one detection sweep: record and log every cluster that is new or has
    grown since it was last detected (g2p_outbreak_detections), and email any
    cluster that is new or has grown since it was last emailed. Returns the
    clusters that actually triggered an email this run (empty list if nothing
    new).
    """
    ensure_tracking_table(engine)
    clusters = detect_outbreak_clusters(engine, window_days, threshold, as_of)

    alerted = []
    for cluster in clusters:
        disease, district = cluster["disease_type"], cluster["district"]
        new_detection = not _already_detected(
            engine, disease, district, cluster["case_count"], cluster["window_start"],
        )
        emailed = _already_alerted(
            engine, disease, district, cluster["case_count"], cluster["window_start"],
        )
        if emailed and not new_detection:
            continue

        if new_detection:
            # Kept before any email is tried: no email problem can lose a detection.
            _record_detection(engine, cluster, EMAIL_SENT if emailed else EMAIL_PENDING, [])
            _logger.warning(
                "Outbreak detected: %s in %s%s, %d notifiable cases since %s (most recent: ear tag %s on %s)",
                plain_code_text(disease), district,
                f", {cluster['region']}" if cluster.get("region") else "",
                cluster["case_count"], cluster["window_start"],
                cluster.get("most_recent_ear_tag") or "-", cluster.get("most_recent_onset"),
            )
        if emailed:
            continue

        recipients: list[str] = []
        try:
            recipients = _resolve_recipients(district)
            status = _send_alert_email(cluster, recipients)
        except Exception:  # noqa: BLE001 - one cluster's email never stops the sweep
            _logger.exception("Outbreak alert email for %s in %s could not be sent", disease, district)
            status = EMAIL_FAILED
        if status == EMAIL_SENT:
            _record_alert(
                engine, disease, district, cluster["case_count"], cluster["window_start"], recipients,
            )
            alerted.append(cluster)
        # else: no _record_alert, so the next sweep retries once recipients/SMTP are fixed.
        _set_detection_email(engine, cluster, status, recipients)
        if status != EMAIL_SENT:
            _logger.warning("Outbreak alert email for %s in %s: %s", disease, district, status)

    return alerted
