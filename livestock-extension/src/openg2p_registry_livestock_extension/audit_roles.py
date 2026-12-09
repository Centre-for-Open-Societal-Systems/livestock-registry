"""The role of the person who approved a change request, for its audit log lines (G2R-731).

AWE's decision webhook names only who decided (its actor), not in what role, and
the audit snapshot runs from that webhook, with no user request in reach. The
approver's roles are in the access token of the staff API call that submits the
decision: the staff-portal client's roles in resource_access, the same roles IAM
grants permissions from. ScopedAweProxyControllerService records them here when a
change request is approved, and write_audit_snapshot reads them back for the
approver it is given (change_request.approved_by).

Both steps are best effort: a role that cannot be read or recorded leaves the
audit line's User Role blank and never blocks an approval.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime

import jwt
from openg2p_fastapi_common.context import get_async_session_maker
from openg2p_fastapi_common.models import BaseORMModel
from sqlalchemy import DateTime, String, Text, or_, select
from sqlalchemy.orm import Mapped, mapped_column

_logger = logging.getLogger("oan-audit-roles")

# Keycloak gives every user these; they say nothing about the person's job.
_GENERIC_ROLES = {"offline_access", "uma_authorization"}


class G2PAuditDecisionRole(BaseORMModel):
    """One approve decision on a change request and the approver's roles at that moment."""

    __tablename__ = "g2p_audit_decision_roles"
    __table_args__ = {"extend_existing": True}

    decision_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    change_request_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    username: Mapped[str | None] = mapped_column(String, nullable=True)
    subject: Mapped[str | None] = mapped_column(String, nullable=True)
    roles: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now)


def _staff_portal_client_id() -> str | None:
    try:
        from openg2p_registry_core.config import Settings

        return Settings.get_config(strict=False).keycloak_client_id
    except Exception:  # noqa: BLE001 - no settings: fall back to every client's roles
        return None


def roles_from_token(token: str, client_id: str | None) -> tuple[str | None, str | None, str | None]:
    """(username, subject, roles) from an access token the staff API has already validated.

    The roles are the staff-portal client's roles, sorted and comma separated; a token
    without them falls back to the realm roles Keycloak does not give everyone. The
    signature is not checked again here: IAM checked it before the request reached the
    service, and nothing is decided from these values, they are only shown.
    """
    try:
        claims = jwt.decode(token, options={"verify_signature": False})
    except (jwt.PyJWTError, TypeError, ValueError):
        return None, None, None
    resource_access = claims.get("resource_access") or {}
    roles = list(((resource_access.get(client_id) or {}).get("roles") or []) if client_id else [])
    if not roles:
        roles = [role for role in ((claims.get("realm_access") or {}).get("roles") or [])
                 if role not in _GENERIC_ROLES and not role.startswith("default-roles-")]
    return claims.get("preferred_username"), claims.get("sub"), ", ".join(sorted(set(roles))) or None


async def record_decision_roles(change_request_id: str, token: str) -> None:
    """Keep the approver's roles for this change request. Never raises."""
    username, subject, roles = roles_from_token(token, _staff_portal_client_id())
    if not (username or subject):
        return
    try:
        async with get_async_session_maker()() as session:
            session.add(G2PAuditDecisionRole(change_request_id=change_request_id, username=username,
                                             subject=subject, roles=roles))
            await session.commit()
    except Exception as error:  # noqa: BLE001 - the decision goes ahead without the role
        _logger.warning("Could not record the approver's role for change request %s: %s",
                        change_request_id, type(error).__name__)


async def decision_role(change_request_id: str, approver: str | None) -> str | None:
    """The roles last recorded for this approver on this change request, else None. Never raises.

    Read in a session of its own so a failure cannot abort the approval's transaction."""
    if not approver:
        return None
    try:
        async with get_async_session_maker()() as session:
            return (await session.execute(
                select(G2PAuditDecisionRole.roles)
                .where(G2PAuditDecisionRole.change_request_id == change_request_id,
                       or_(G2PAuditDecisionRole.username == approver, G2PAuditDecisionRole.subject == approver))
                .order_by(G2PAuditDecisionRole.recorded_at.desc())
                .limit(1)
            )).scalar_one_or_none()
    except Exception as error:  # noqa: BLE001 - the audit line is written without the role
        _logger.warning("Could not read the approver's role for change request %s: %s",
                        change_request_id, type(error).__name__)
        return None
