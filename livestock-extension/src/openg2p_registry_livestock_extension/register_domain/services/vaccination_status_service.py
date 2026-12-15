"""Vaccination Status from the animal's vaccination records: NONE with no
vaccination on file, OVERDUE once the most recent vaccination's
next_due_date has passed, UP_TO_DATE otherwise. sync_animal_vaccination_status
sets it when a vaccination is logged or a new animal is approved; the daily
sweep below flips animals to OVERDUE as time passes their due date.

Mirrors gen1's `g2p.livestock.vaccination._cron_flag_overdue_vaccinations()`
(g2p_livestock_registry/models/livestock_event.py). UP_TO_DATE is set the
moment a Vaccination is logged (see
g2p_register_domain_service_vaccination.py's post_approve/post_ingest); this
sweep is the other half — the daily check that notices time has passed the
due date and flips the animal's status forward. Unlike the email reminders
(vaccination_reminder_service.py), this changes the animal's own record, not
just a notification, so it needs no dedup/tracking table of its own — a
NOT-yet-OVERDUE animal past its due date is, by definition, something this
sweep should always correct, every run, until a fresh vaccination is logged
(post_approve/post_ingest resets it to UP_TO_DATE again).

Plain, engine-parameterized function for the same reason the other reminder
services are — callable from the scheduled celery-beat task
(vaccination_reminder_beat_producer.py, which already runs the vaccination
email reminders daily — this sweep piggybacks on that same task rather than
adding a whole new core-patch/schedule entry) and callable directly for a
same-day test.
"""

import logging
from datetime import date

from sqlalchemy import or_, select, text
from sqlalchemy.engine import Engine

from .local_date import local_today

_logger = logging.getLogger("g2p-reminder-alerts")

UP_TO_DATE = "UP_TO_DATE"
OVERDUE = "OVERDUE"
NONE = "NONE"


def status_from_latest_vaccination(has_vaccination: bool, next_due_date: date | None, as_of: date) -> str:
    """An animal's Vaccination Status from its most recent vaccination (E2E
    TC43/TC45): no vaccination on file -> NONE; the most recent one's
    next_due_date has passed -> OVERDUE; otherwise UP_TO_DATE (including a
    vaccine with no schedule, whose next_due_date is unknown)."""
    if not has_vaccination:
        return NONE
    if next_due_date is not None and next_due_date < as_of:
        return OVERDUE
    return UP_TO_DATE


async def sync_animal_vaccination_status(session, animal, vaccination_model, as_of: date | None = None) -> str | None:
    """Set `animal.vaccination_status` from its vaccinations on the register.

    Called when a vaccination is logged (a backdated one whose due date has
    already passed must read OVERDUE straight away, not UP_TO_DATE until the
    next daily sweep) and when a new animal first reaches the register (an
    animal registered with no vaccination history reads NONE, whatever the
    intake said). Vaccinations name their animal in `ear_tag_id` by its ear
    tag or, for a flock, its secondary identifier, under the same Livestock
    record. A DECEASED animal is left alone, as the sweep does. Returns the
    status set, or None when the animal was skipped.
    """
    if animal is None or getattr(animal, "health_status", None) == "DECEASED":
        return None
    identifiers = [value for value in (animal.ear_tag_id, getattr(animal, "secondary_identifier", None)) if value]
    if not identifiers:
        return None
    query = (
        select(vaccination_model.next_due_date)
        .where(
            vaccination_model.link_internal_record_id == animal.link_internal_record_id,
            or_(*(vaccination_model.ear_tag_id == value for value in identifiers)),
            or_(vaccination_model.record_status.is_(None), vaccination_model.record_status == "ACTIVE"),
        )
        .order_by(vaccination_model.vaccination_date.desc().nulls_last(), vaccination_model.created_at.desc())
        .limit(1)
    )
    latest = (await session.execute(query)).first()
    status = status_from_latest_vaccination(latest is not None, latest[0] if latest else None, as_of or local_today())
    if animal.vaccination_status != status:
        animal.vaccination_status = status
        await session.flush()
        _logger.info("Animal %s: vaccination_status set to %s", identifiers[0], status)
    return status


def flag_overdue_vaccinations(engine: Engine, as_of: date | None = None) -> list[str]:
    """Flip every animal whose most recent vaccination's next_due_date has
    passed to OVERDUE, whatever status it held (UP_TO_DATE, NONE or blank:
    an animal that has a vaccination on file is never NONE). "Most recent" =
    highest vaccination_date on file for that (ear_tag_id, livestock) pair —
    an earlier vaccination's due date doesn't matter once a later one has
    been logged. The vaccination names the animal by ear tag or, for a flock,
    by secondary identifier. A DECEASED animal is left alone — it is no
    longer due anything. Returns the identifiers flipped this run.
    """
    as_of = as_of or local_today()

    query = text("""
        WITH latest_vaccination AS (
            SELECT DISTINCT ON (ear_tag_id, link_internal_record_id)
                ear_tag_id, link_internal_record_id, next_due_date
            FROM g2p_register_vaccinations
            WHERE record_status = 'ACTIVE' AND ear_tag_id IS NOT NULL
            ORDER BY ear_tag_id, link_internal_record_id, vaccination_date DESC NULLS LAST
        )
        UPDATE g2p_register_animals a
        SET vaccination_status = 'OVERDUE'
        FROM latest_vaccination lv
        WHERE (a.ear_tag_id = lv.ear_tag_id OR a.secondary_identifier = lv.ear_tag_id)
          AND a.link_internal_record_id = lv.link_internal_record_id
          AND a.record_status = 'ACTIVE'
          AND a.vaccination_status IS DISTINCT FROM 'OVERDUE'
          AND a.health_status IS DISTINCT FROM 'DECEASED'
          AND lv.next_due_date IS NOT NULL
          AND lv.next_due_date < :as_of
        RETURNING COALESCE(a.ear_tag_id, a.secondary_identifier)
    """)

    with engine.begin() as conn:
        flagged = conn.execute(query, {"as_of": as_of}).scalars().all()

    if flagged:
        _logger.info("Vaccination status: flagged %d animal(s) OVERDUE: %s", len(flagged), flagged)
    return list(flagged)
