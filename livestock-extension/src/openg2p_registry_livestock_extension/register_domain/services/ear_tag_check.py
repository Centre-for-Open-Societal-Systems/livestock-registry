from .domain_validation_utils import ear_tag_exists, normalize_event_ear_tag, validation_error


class EarTagExistsMixin:
    """The ear tag of an event must belong to an animal in the form or the register."""

    async def _validate_ear_tag_exists(self, record: dict, application_reference: str | None = None) -> None:
        value = normalize_event_ear_tag(record)
        if value is None:
            return
        if not await ear_tag_exists(value, application_reference=application_reference):
            validation_error(
                f"No animal with ear tag {str(value).strip()} in this form or the register. "
                "Add it under Livestock details first, or check for a typo."
            )
