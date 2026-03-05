import json
from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models.agent_session import AgentSession
from app.models.user import User


def _safe_answers_json(raw: str | None) -> dict:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def build_user_investor_state(*, user: User) -> dict:
    answers = _safe_answers_json(user.assessment_answers_json)
    return {
        "userName": user.full_name,
        "investmentProfile": user.assessment_level or "unknown",
        "investmentMode": user.assessment_mode_preference or "manual",
        "experienceYears": answers.get("experience_years"),
        "riskToleranceLevel": answers.get("risk_tolerance"),
        "marketKnowledge": answers.get("market_knowledge"),
    }


def create_local_agent_session(
    *,
    session: Session,
    user_id: int,
    agent_id: int,
    session_id: str,
    session_name: str,
    state: dict,
) -> AgentSession:
    now = datetime.now(timezone.utc)
    row = AgentSession(
        user_id=user_id,
        agent_id=agent_id,
        session_id=session_id,
        session_name=session_name,
        state_json=json.dumps(state, separators=(",", ":"), ensure_ascii=True),
        is_active=True,
        last_used_at=now,
        created_at=now,
        updated_at=now,
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def get_local_agent_session(
    *,
    session: Session,
    user_id: int,
    agent_id: int,
    session_id: str,
) -> AgentSession | None:
    statement = select(AgentSession).where(
        AgentSession.user_id == user_id,
        AgentSession.agent_id == agent_id,
        AgentSession.session_id == session_id,
        AgentSession.is_active.is_(True),
    )
    return session.exec(statement).first()


def touch_local_agent_session(*, session: Session, row: AgentSession) -> None:
    now = datetime.now(timezone.utc)
    row.last_used_at = now
    row.updated_at = now
    session.add(row)
    session.commit()
