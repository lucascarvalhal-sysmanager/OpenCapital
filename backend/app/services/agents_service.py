from sqlmodel import Session, select

from app.models.agent import Agent


def list_agents(*, session: Session) -> list[dict]:
    rows = session.exec(select(Agent).order_by(Agent.id.asc())).all()
    return [
        {
            "id": row.id,
            "name": row.name,
            "description": row.description,
            "status": row.status,
            "actionLabel": row.action_label,
            "markets": [market.strip() for market in row.markets.split(",") if market.strip()],
        }
        for row in rows
    ]


def get_agent_by_name(*, session: Session, agent_name: str) -> Agent | None:
    statement = select(Agent).where(Agent.name == agent_name)
    return session.exec(statement).first()
