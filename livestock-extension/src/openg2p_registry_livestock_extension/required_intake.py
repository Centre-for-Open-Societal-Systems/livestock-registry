"""A livestock intake cannot be saved or submitted with a required field empty.

The platform validates only the fields a section save carries (the staff UI
omits the ones nobody touched) and checks nothing at submit. This mixin makes
`widget-required` in the section metadata (required_fields.py) binding on the
server, for every channel: web, ODK and partner ingestion all save sections and
finalize through this service.

- save: the section being saved, merged with what the submission already
  stores for it, must have every required field. "Next" on an empty required
  section is refused, naming the fields;
- finalize: the Farmer ID and one Fayda Alias Number must be stored, and every section of the form must be complete, including sections
  never opened, so an incomplete submission never starts an approval.

An incomplete ingestion is refused with the same readable sentence. The
ingestion worker records a service error on the ingestion row, so nothing
crashes and nobody has to read a log.

Put it first in the intake service's bases.
"""

import logging

from .required_fields import identity_problems, join_sentences, section_problems

_logger = logging.getLogger("oan-required-fields")

_STORED_ONLY = {"submission_id", "section_id"}


def refuse(problems: list[str]) -> None:
    from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException

    raise G2PRegistryException(
        code=G2PRegistryErrorCodes.REQUEST_VALIDATION_ERROR.value[1],
        message=join_sentences(problems),
    )


def _incomplete(message: str):
    from openg2p_registry_core.schemas.intake_form import IntakeSubmissionValidationIssue

    return IntakeSubmissionValidationIssue(code="SUBMISSION_INCOMPLETE", message=join_sentences([message]))


class RequiredFieldsMixin:
    async def _required_messages(self) -> dict:
        from .register_domain.services.field_rules import _translations

        return await _translations()

    async def save_intake_form_submission_with_session(
        self, submission_id, section_id, section_payload, section_register_id,
        form_id, register_id, created_by, session, documents=None,
    ):
        problems = await self._required_on_save(
            submission_id, section_id, section_payload, section_register_id, session)
        if problems:
            refuse(problems)
        return await super().save_intake_form_submission_with_session(
            submission_id, section_id, section_payload, section_register_id,
            form_id, register_id, created_by, session, documents=documents)

    async def finalize_submission_with_session(
        self, submission_id, session, *args, required_checked=False, **kwargs
    ):
        # required_checked: the caller already ran ensure_complete_on_finalize.
        if not required_checked:
            await self.ensure_complete_on_finalize(submission_id, session)
        return await super().finalize_submission_with_session(submission_id, session, *args, **kwargs)

    async def ensure_complete_on_finalize(self, submission_id, session) -> None:
        problems = await self._required_on_finalize(submission_id, session)
        if problems:
            refuse(problems)

    async def validate_submission_for_approval_with_session(self, submission_id, session):
        """Validate says what Submit will say: the platform's row and link
        checks, then the completeness checks Submit runs, so a draft is not
        reported valid and then refused."""
        result = await super().validate_submission_for_approval_with_session(submission_id, session)
        for problem in dict.fromkeys(await self._required_on_finalize(submission_id, session)):
            result.issues.append(_incomplete(problem))
        result.is_valid = not result.issues
        return result

    async def _required_on_save(
        self, submission_id, section_id, section_payload, section_register_id, session
    ) -> list[str]:
        section = await self._get_section_or_error(section_id, session)
        stored = await self._stored_records(submission_id, section_register_id, session)
        surviving = [r for r in self._records_for_validation(section_payload) if isinstance(r, dict)]
        records = []
        for record in surviving:
            known = stored.get(str(record.get("internal_record_id") or ""))
            if known is None and not section.is_list and len(stored) == 1:
                known = next(iter(stored.values()))
            changes = {k: v for k, v in record.items() if k != "edit_action"}
            records.append({**(known or {}), **changes})
        values = {section_register_id: records[0] if records else {}}
        return section_problems(
            section.section_ui_schema or {}, bool(section.is_list), records, values,
            await self._required_messages())

    async def _required_on_finalize(self, submission_id, session) -> list[str]:
        submission = await self._get_submission_or_error(submission_id, session)
        sections = await self._get_form_sections(submission.form_id, session)
        gathered = []
        values: dict = {}
        for section in sections:
            records = await self._section_records(submission.submission_id, section, session)
            gathered.append((section, records))
            if not section.is_list and records and not values.get(section.section_register_id):
                values[section.section_register_id] = records[0]
        messages = await self._required_messages()
        problems: list[str] = identity_problems(
            [r for _, records in gathered for r in records if isinstance(r, dict)], messages)
        for section, records in gathered:
            problems += section_problems(
                section.section_ui_schema or {}, bool(section.is_list), records, values, messages)
        return problems

    async def _stored_records(self, submission_id, section_register_id, session) -> dict[str, dict]:
        """The rows the submission already stores for a register, by record id."""
        if not submission_id:
            return {}
        try:
            submission = await self._get_submission_or_error(submission_id, session)
            intake_class = await self._resolve_intake_form_class(section_register_id, session)
            rows = await self._get_intake_rows(intake_class, submission.submission_id, session)
        except Exception as error:  # noqa: BLE001 - an unknown submission is the platform's to report
            _logger.warning("required fields: no stored rows for submission %s (%s)", submission_id, type(error).__name__)
            return {}
        return {str(k): self._serialize_model(v, _STORED_ONLY) for k, v in rows.items()}

    async def _section_records(self, submission_id, section, session) -> list[dict]:
        from sqlalchemy import select

        intake_class = await self._resolve_intake_form_class(section.section_register_id, session)
        rows = (await session.execute(select(intake_class).where(
            *self._submission_section_filters(intake_class, submission_id, section.section_id)))).scalars().all()
        return [self._serialize_model(row, _STORED_ONLY) for row in rows]
