from .domain_validation_utils import (
    ensure_ear_tags_belong_to_submission,
    intake_rows_as_records,
    submission_ids_of,
)


class EventIntakeCheckMixin:
    """Intake checks of the registers whose events can be entered twice."""

    async def post_intake_upsert(self, rows: list, session) -> None:
        """Scoped ear-tag check (see ensure_ear_tags_belong_to_submission)
        and the intake-side duplicate check: only here do the rows carry the
        submission they belong to, which the search must leave out."""
        await ensure_ear_tags_belong_to_submission(rows)
        await self._validate_no_duplicate_events(
            intake_rows_as_records(rows), search=("intake",), exclude_submission_ids=submission_ids_of(rows)
        )
