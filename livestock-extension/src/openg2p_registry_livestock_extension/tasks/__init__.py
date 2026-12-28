"""Domain-owned native Celery imports and additive schedules."""
from celery import current_app
from .audit_log_retention_beat_producer import audit_log_retention_beat_producer
from .outbreak_alert_beat_producer import outbreak_alert_beat_producer
from .vaccination_reminder_beat_producer import vaccination_reminder_beat_producer
from .approval_pending_reminder_beat_producer import approval_pending_reminder_beat_producer
from .calving_reminder_beat_producer import calving_reminder_beat_producer

DOMAIN_SCHEDULE = {
    "audit_log_retention_beat_producer": 86400.0,
    "outbreak_alert_beat_producer": 900.0,
    # Hourly, not daily: beat counts the interval from its own start and keeps
    # its schedule in /tmp, so a daily task postponed itself by a day on every
    # restart and an animal could stay UP_TO_DATE long after its due date (E2E
    # TC43). The sweep is idempotent and the reminder emails are deduplicated.
    "vaccination_reminder_beat_producer": 3600.0,
    "approval_pending_reminder_beat_producer": 86400.0,
    "calving_reminder_beat_producer": 86400.0,
    "farmer_notice_release": 60.0,
}
current_app.conf.beat_schedule = {
    **(current_app.conf.beat_schedule or {}),
    **{name: {"task": name, "schedule": frequency} for name, frequency in DOMAIN_SCHEDULE.items()},
}

# The worker saves ODK and other ingested intakes: give it the API's intake service (intake_worker.py).
from .. import intake_worker  # noqa: E402,F401

# Farmer notices that waited for a change request (pipeline_change_request.py), on the worker that applies them.
from celery import shared_task  # noqa: E402
from openg2p_registry_celery_worker.engine import Engine  # noqa: E402
from ..pipeline_change_request import release_waiting_notices  # noqa: E402


@shared_task(name="farmer_notice_release", queue="registry_worker_queue")
def farmer_notice_release():
    release_waiting_notices(Engine.get_engine())
