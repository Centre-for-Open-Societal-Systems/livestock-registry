from sqlalchemy import select


class IntakeParentLinkMixin:
    """Links a child intake row to the livestock row of the same submission.

    List it before G2PIntakeForm, so it takes the place of the platform method.
    """

    async def get_link_internal_record_id(self, session):
        from .livestock import G2PIntakeFormLivestock
        result = await session.execute(
            select(G2PIntakeFormLivestock).where(
                G2PIntakeFormLivestock.submission_id == self.submission_id
            )
        )
        parent = result.scalars().first()
        if parent:
            self.link_internal_record_id = parent.internal_record_id
