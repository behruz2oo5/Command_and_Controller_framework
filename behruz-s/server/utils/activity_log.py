"""
Activity/audit logging helper.

This writes to the SQL `logs` table (models.Log) so the dashboard Logs page can
show user/admin actions like login/register/logout.
"""

from __future__ import annotations

from typing import Optional

from flask import g, request

from models import Log, close_session, get_session


def log_event(
    *,
    action_type: str,
    action: str,
    result: str = "success",
    details: Optional[str] = None,
    user_id: Optional[int] = None,
    agent_id: Optional[int] = None,
    ip_address: Optional[str] = None,
    duration_ms: Optional[int] = None,
) -> Optional[int]:
    """
    Persist a row into the activity logs table.

    Returns the created log id, or None if the insert fails.
    """
    session = get_session()
    try:
        if user_id is None:
            try:
                user_id = getattr(g, "current_user", {}).get("user_id")
            except Exception:
                user_id = None

        if ip_address is None:
            try:
                ip_address = request.remote_addr
            except Exception:
                ip_address = None

        entry = Log(
            agent_id=agent_id,
            user_id=user_id,
            action_type=action_type,
            action=action,
            details=details,
            result=result,
            ip_address=ip_address,
            duration_ms=duration_ms,
        )
        session.add(entry)
        session.commit()
        return entry.id
    finally:
        close_session(session)


def safe_log_event(**kwargs) -> None:
    """Best-effort wrapper that never raises (logging must not break requests)."""
    try:
        log_event(**kwargs)
    except Exception:
        return None

