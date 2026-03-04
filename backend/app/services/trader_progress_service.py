from dataclasses import dataclass

from sqlalchemy import func
from sqlmodel import Session, select

from app.models.operation import Operation
from app.models.user import User


@dataclass(frozen=True)
class RankThreshold:
    name: str
    min_xp: int


RANK_THRESHOLDS: tuple[RankThreshold, ...] = (
    RankThreshold(name="Trader", min_xp=0),
    RankThreshold(name="Analista", min_xp=500),
    RankThreshold(name="Estrategista", min_xp=1200),
    RankThreshold(name="Elite", min_xp=2500),
)


def _calculate_xp_total(session: Session, user_id: int) -> int:
    total_operations = session.exec(
        select(func.count()).select_from(Operation).where(Operation.user_id == user_id)
    ).one()

    wins = session.exec(
        select(func.count())
        .select_from(Operation)
        .where(Operation.user_id == user_id, Operation.result_amount > 0)
    ).one()

    positive_result_total = session.exec(
        select(func.coalesce(func.sum(Operation.result_amount), 0))
        .where(Operation.user_id == user_id, Operation.result_amount > 0)
    ).one()

    base_xp = int(total_operations) * 100
    win_bonus = int(wins) * 50
    pnl_bonus = int(float(positive_result_total) // 10)
    return max(base_xp + win_bonus + pnl_bonus, 0)


def _resolve_rank(xp_total: int) -> tuple[RankThreshold, RankThreshold | None]:
    current = RANK_THRESHOLDS[0]
    next_rank: RankThreshold | None = None

    for idx, rank in enumerate(RANK_THRESHOLDS):
        if xp_total >= rank.min_xp:
            current = rank
            next_rank = RANK_THRESHOLDS[idx + 1] if idx + 1 < len(RANK_THRESHOLDS) else None
        else:
            break

    return current, next_rank


def get_trader_progress(*, session: Session, user: User) -> dict:
    xp_total = _calculate_xp_total(session=session, user_id=user.id)
    current_rank, next_rank = _resolve_rank(xp_total=xp_total)

    if next_rank is None:
        return {
            "user_id": user.id,
            "current_rank": current_rank.name,
            "xp_total": xp_total,
            "next_rank": None,
            "next_rank_xp": current_rank.min_xp,
            "xp_to_next_rank": 0,
            "progress_percent": 100,
        }

    xp_to_next_rank = max(next_rank.min_xp - xp_total, 0)
    current_floor = current_rank.min_xp
    next_floor = next_rank.min_xp
    span = max(next_floor - current_floor, 1)
    progressed = min(max(xp_total - current_floor, 0), span)
    progress_percent = int(round((progressed / span) * 100))

    return {
        "user_id": user.id,
        "current_rank": current_rank.name,
        "xp_total": xp_total,
        "next_rank": next_rank.name,
        "next_rank_xp": next_rank.min_xp,
        "xp_to_next_rank": xp_to_next_rank,
        "progress_percent": progress_percent,
    }
