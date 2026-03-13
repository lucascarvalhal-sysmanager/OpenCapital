"""Gamification engine — XP accrual, rank progression, streaks, and missions."""
from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import structlog
from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from app.core.firebase import get_firebase_app

logger = structlog.get_logger("gamification_service")

DEFAULT_RANK_THRESHOLDS: dict[str, int] = {
    "Trader": 0,
    "Analista": 100,
    "Estrategista": 500,
    "Mestre": 2000,
}

_DEFAULT_PAGE_SIZE = 20
_MAX_PAGE_SIZE = 50


def _ts_in_week(ts: Any, week_start: datetime) -> bool:
    """Check if a timestamp falls within the current week (from week_start onwards)."""
    if ts is None:
        return False
    if hasattr(ts, "timestamp"):
        return ts >= week_start
    return False


class GamificationService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    # ─── Public ───

    def award_xp(
        self,
        *,
        user_id: str,
        source: str,
        action: str,
        xp_amount: int,
    ) -> dict[str, Any]:
        """Award XP to a user, create event, and handle rank progression."""
        if not user_id:
            raise ValueError("user_id must not be empty")
        if not source:
            raise ValueError("source must not be empty")
        if not action:
            raise ValueError("action must not be empty")
        if xp_amount <= 0:
            raise ValueError("xp_amount must be positive")

        user_ref = self.db.collection("users").document(user_id)
        user_doc = user_ref.get()
        user_data = user_doc.to_dict() or {} if user_doc.exists else {}

        current_xp = user_data.get("xp", 0) or 0
        current_rank = user_data.get("rank", "Trader") or "Trader"
        new_xp = current_xp + xp_amount

        rank_config = self._load_rank_config()
        new_rank = self._resolve_rank(new_xp, rank_config)
        rank_up = new_rank != current_rank

        # Create XP event in subcollection
        event_ref = self.db.collection(f"users/{user_id}/xp_events").document()
        event_ref.set({
            "source": source,
            "action": action,
            "xp_amount": xp_amount,
            "timestamp": firestore.SERVER_TIMESTAMP,
        })

        # Update user doc
        update: dict[str, Any] = {"xp": new_xp, "rank": new_rank}
        user_ref.update(update)

        logger.info(
            "xp_awarded",
            user_id=user_id,
            source=source,
            action=action,
            xp_amount=xp_amount,
            xp_total=new_xp,
            rank=new_rank,
            rank_up=rank_up,
        )

        result: dict[str, Any] = {
            "xp_awarded": xp_amount,
            "xp_total": new_xp,
            "rank": new_rank,
            "rank_up": rank_up,
        }
        if rank_up:
            result["new_rank"] = new_rank
        return result

    def get_profile(self, *, user_id: str) -> dict[str, Any]:
        """Return gamification profile: xp, rank, progress to next rank."""
        user_ref = self.db.collection("users").document(user_id)
        user_doc = user_ref.get()

        if not user_doc.exists:
            raise ValueError(f"User {user_id} not found")

        user_data = user_doc.to_dict() or {}
        xp = user_data.get("xp", 0) or 0
        rank_config = self._load_rank_config()
        rank = self._resolve_rank(xp, rank_config)

        thresholds = rank_config or DEFAULT_RANK_THRESHOLDS
        sorted_ranks = sorted(thresholds.items(), key=lambda t: t[1])

        current_idx = next(
            (i for i, (r, _) in enumerate(sorted_ranks) if r == rank),
            0,
        )

        is_max_rank = current_idx >= len(sorted_ranks) - 1
        if is_max_rank:
            next_rank_threshold = None
            xp_to_next_rank = 0
            rank_progress_pct = 100.0
        else:
            current_threshold = sorted_ranks[current_idx][1]
            next_threshold = sorted_ranks[current_idx + 1][1]
            next_rank_threshold = next_threshold
            xp_to_next_rank = max(next_threshold - xp, 0)
            range_size = next_threshold - current_threshold
            progress = xp - current_threshold
            rank_progress_pct = round((progress / range_size) * 100, 1) if range_size > 0 else 0.0

        return {
            "xp": xp,
            "rank": rank,
            "next_rank_threshold": next_rank_threshold,
            "xp_to_next_rank": xp_to_next_rank,
            "rank_progress_pct": rank_progress_pct,
        }

    def list_xp_events(
        self,
        *,
        user_id: str,
        page_size: int = _DEFAULT_PAGE_SIZE,
        start_after: str | None = None,
    ) -> dict[str, Any]:
        """List XP events for a user, paginated, newest first."""
        page_size = min(max(page_size, 1), _MAX_PAGE_SIZE)

        col = self.db.collection(f"users/{user_id}/xp_events")
        query = col.order_by("timestamp", direction=firestore.Query.DESCENDING)

        if start_after:
            cursor_ref = col.document(start_after)
            cursor_doc = cursor_ref.get()
            if cursor_doc.exists:
                query = query.start_after(cursor_doc)

        docs = list(query.limit(page_size + 1).stream())
        has_next = len(docs) > page_size
        docs = docs[:page_size]

        items = []
        for doc in docs:
            data = doc.to_dict() or {}
            ts = data.get("timestamp")
            items.append({
                "id": doc.id,
                "source": data.get("source"),
                "action": data.get("action"),
                "xp_amount": data.get("xp_amount"),
                "timestamp": ts.isoformat() if hasattr(ts, "isoformat") else ts,
            })

        return {
            "items": items,
            "page_size": page_size,
            "has_next": has_next,
        }

    # ─── Streak ───

    def check_streak(self, *, user_id: str) -> dict[str, Any]:
        """Check and update daily streak for a user."""
        if not user_id:
            raise ValueError("user_id must not be empty")

        user_ref = self.db.collection("users").document(user_id)
        user_doc = user_ref.get()
        user_data = user_doc.to_dict() or {} if user_doc.exists else {}

        today = date.today().isoformat()
        streak = user_data.get("streak", 0) or 0
        last_date = user_data.get("streak_last_date")

        if last_date == today:
            return {"streak": streak, "streak_updated": False, "streak_last_date": today}

        if last_date:
            last = date.fromisoformat(last_date)
            yesterday = date.today() - timedelta(days=1)
            if last == yesterday:
                streak += 1
            else:
                streak = 1
        else:
            streak = 1

        user_ref.update({"streak": streak, "streak_last_date": today})

        logger.info("streak_updated", user_id=user_id, streak=streak, date=today)
        return {"streak": streak, "streak_updated": True, "streak_last_date": today}

    # ─── Missions ───

    def list_missions(
        self,
        *,
        mission_type: str | None = None,
        user_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """List active missions, optionally with user progress."""
        query = self.db.collection("gamification_missions")
        docs = list(query.stream())

        # Load user progress if user_id provided
        progress_map: dict[str, dict[str, Any]] = {}
        if user_id:
            progress_docs = list(
                self.db.collection(f"users/{user_id}/gamification_progress").stream()
            )
            for pdoc in progress_docs:
                pdata = pdoc.to_dict() or {}
                progress_map[pdoc.id] = pdata

        items = []
        for doc in docs:
            data = doc.to_dict() or {}
            if not data.get("is_active", True):
                continue
            if mission_type and data.get("type") != mission_type:
                continue

            item: dict[str, Any] = {
                "id": doc.id,
                "title": data.get("title"),
                "description": data.get("description"),
                "xp_reward": data.get("xp_reward"),
                "type": data.get("type"),
                "criteria": data.get("criteria"),
                "is_active": data.get("is_active", True),
            }

            if user_id:
                prog = progress_map.get(doc.id)
                item["progress"] = {
                    "completed": prog.get("completed", False) if prog else False,
                    "completed_at": self._format_ts(prog.get("completed_at")) if prog else None,
                    "xp_earned": prog.get("xp_earned", 0) if prog else 0,
                } if prog else {"completed": False, "completed_at": None, "xp_earned": 0}

            items.append(item)

        return items

    def list_all_missions(self) -> list[dict[str, Any]]:
        """List all missions (admin view, includes inactive)."""
        docs = list(self.db.collection("gamification_missions").stream())
        items = []
        for doc in docs:
            data = doc.to_dict() or {}
            items.append({
                "id": doc.id,
                "title": data.get("title"),
                "description": data.get("description"),
                "xp_reward": data.get("xp_reward"),
                "type": data.get("type"),
                "criteria": data.get("criteria"),
                "is_active": data.get("is_active", True),
                "created_by": data.get("created_by"),
                "created_at": self._format_ts(data.get("created_at")),
                "updated_at": self._format_ts(data.get("updated_at")),
            })
        return items

    def create_mission(self, *, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        """Create a new mission."""
        ref = self.db.collection("gamification_missions").document()
        doc: dict[str, Any] = {
            "title": payload["title"],
            "description": payload.get("description", ""),
            "xp_reward": payload["xp_reward"],
            "type": payload.get("type", "daily"),
            "criteria": payload.get("criteria", {}),
            "is_active": payload.get("is_active", True),
            "created_by": user_uid,
            "created_at": firestore.SERVER_TIMESTAMP,
            "updated_at": firestore.SERVER_TIMESTAMP,
        }
        ref.set(doc)
        logger.info("mission_created", mission_id=ref.id, title=payload["title"])
        return {"id": ref.id, **{k: v for k, v in doc.items() if k not in ("created_at", "updated_at")}}

    def update_mission(self, *, mission_id: str, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        """Update an existing mission."""
        from app.core.exceptions import AppException

        ref = self.db.collection("gamification_missions").document(mission_id)
        doc = ref.get()
        if not doc.exists:
            raise AppException(code="MISSION_NOT_FOUND", detail="Missao nao encontrada", status_code=404)

        update: dict[str, Any] = {"updated_at": firestore.SERVER_TIMESTAMP}
        for field in ("title", "description", "xp_reward", "type", "criteria", "is_active"):
            if field in payload:
                update[field] = payload[field]

        ref.update(update)
        logger.info("mission_updated", mission_id=mission_id)
        data = doc.to_dict() or {}
        data.update({k: v for k, v in update.items() if k != "updated_at"})
        return {"id": mission_id, **data}

    def delete_mission(self, *, mission_id: str) -> None:
        """Delete a mission."""
        from app.core.exceptions import AppException

        ref = self.db.collection("gamification_missions").document(mission_id)
        doc = ref.get()
        if not doc.exists:
            raise AppException(code="MISSION_NOT_FOUND", detail="Missao nao encontrada", status_code=404)
        ref.delete()
        logger.info("mission_deleted", mission_id=mission_id)

    # ─── Mission Progress ───

    def complete_mission(self, *, user_id: str, mission_id: str) -> dict[str, Any]:
        """Complete a mission for a user, awarding XP."""
        from app.core.exceptions import AppException

        # Validate mission exists and is active
        mission_ref = self.db.collection("gamification_missions").document(mission_id)
        mission_doc = mission_ref.get()
        if not mission_doc.exists:
            raise AppException(code="MISSION_NOT_FOUND", detail="Missao nao encontrada", status_code=404)

        mission_data = mission_doc.to_dict() or {}
        if not mission_data.get("is_active", True):
            raise AppException(code="MISSION_INACTIVE", detail="Missao esta inativa", status_code=400)

        # Check if already completed
        progress_ref = self.db.collection(f"users/{user_id}/gamification_progress").document(mission_id)
        progress_doc = progress_ref.get()
        if progress_doc.exists:
            existing = progress_doc.to_dict() or {}
            if existing.get("completed"):
                return {
                    "already_completed": True,
                    "completed_at": self._format_ts(existing.get("completed_at")),
                    "xp_earned": existing.get("xp_earned", 0),
                }

        xp_reward = mission_data.get("xp_reward", 0)

        # Save progress
        progress_ref.set({
            "mission_id": mission_id,
            "completed": True,
            "completed_at": firestore.SERVER_TIMESTAMP,
            "xp_earned": xp_reward,
        })

        # Award XP
        xp_result: dict[str, Any] = {}
        if xp_reward > 0:
            xp_result = self.award_xp(
                user_id=user_id,
                source="gamification",
                action="mission_completed",
                xp_amount=xp_reward,
            )

        logger.info(
            "mission_completed",
            user_id=user_id,
            mission_id=mission_id,
            xp_reward=xp_reward,
        )

        return {
            "already_completed": False,
            "mission_id": mission_id,
            "xp_earned": xp_reward,
            "xp_result": xp_result,
        }

    # ─── Leaderboard ───

    def recalculate_leaderboard(self, *, period_type: str = "weekly") -> dict[str, Any]:
        """Recalculate leaderboard for the current period."""
        today = date.today()
        iso = today.isocalendar()
        period_key = f"{period_type}-{iso.year}-W{iso.week:02d}"

        # Find week boundaries (Monday to Sunday)
        monday = today - timedelta(days=today.weekday())
        week_start = datetime(monday.year, monday.month, monday.day, tzinfo=UTC)

        # Fetch all users with xp > 0
        users_col = self.db.collection("users")
        user_docs = list(users_col.stream())

        rankings: list[dict[str, Any]] = []

        for user_doc in user_docs:
            user_data = user_doc.to_dict() or {}
            if not user_data.get("xp", 0):
                continue

            # Sum XP events for the current week
            events_col = self.db.collection(f"users/{user_doc.id}/xp_events")
            try:
                query = events_col.where(filter=FieldFilter("timestamp", ">=", week_start))
                event_docs = list(query.stream())
            except Exception:
                # Fallback: if where() not supported in fakes, stream all and filter
                event_docs = list(events_col.stream())
                event_docs = [
                    e for e in event_docs
                    if _ts_in_week(e.to_dict().get("timestamp") if e.to_dict() else None, week_start)
                ]

            weekly_xp = sum(
                (e.to_dict() or {}).get("xp_amount", 0) for e in event_docs
            )

            if weekly_xp > 0:
                # Resolve display name: try Firestore fields, then Firebase Auth
                display_name = (
                    user_data.get("user_name")
                    or user_data.get("display_name")
                    or user_data.get("name")
                    or ""
                )
                if not display_name:
                    try:
                        from firebase_admin import auth as fb_auth
                        fb_user = fb_auth.get_user(user_doc.id)
                        display_name = fb_user.display_name or fb_user.email or user_doc.id
                    except Exception:
                        display_name = user_doc.id
                rankings.append({
                    "user_id": user_doc.id,
                    "display_name": display_name,
                    "xp": weekly_xp,
                    "rank": user_data.get("rank", "Trader"),
                })

        # Sort by XP desc, take top 50, assign positions
        rankings.sort(key=lambda r: r["xp"], reverse=True)
        top_50 = rankings[:50]
        for i, entry in enumerate(top_50, start=1):
            entry["position"] = i

        # Save to Firestore
        lb_ref = self.db.collection("leaderboard").document(period_key)
        lb_ref.set({
            "period": period_key,
            "rankings": top_50,
            "updated_at": firestore.SERVER_TIMESTAMP,
        })

        logger.info("leaderboard_recalculated", period=period_key, entries=len(top_50))

        return {
            "period": period_key,
            "entries_count": len(top_50),
            "rankings": top_50,
        }

    def get_leaderboard(
        self,
        *,
        period_type: str = "weekly",
        user_id: str | None = None,
    ) -> dict[str, Any]:
        """Get leaderboard for the current period."""
        today = date.today()
        iso = today.isocalendar()
        period_key = f"{period_type}-{iso.year}-W{iso.week:02d}"

        lb_ref = self.db.collection("leaderboard").document(period_key)
        lb_doc = lb_ref.get()

        if not lb_doc.exists:
            return {
                "period": period_key,
                "rankings": [],
                "updatedAt": None,
                "myPosition": None,
            }

        lb_data = lb_doc.to_dict() or {}
        raw_rankings = lb_data.get("rankings", [])
        updated_at = self._format_ts(lb_data.get("updated_at"))

        # Convert rankings to camelCase for frontend consistency
        rankings = [
            {
                "position": r.get("position", 0),
                "userId": r.get("user_id", ""),
                "displayName": r.get("display_name", r.get("name", "")),
                "xp": r.get("xp", 0),
                "rank": r.get("rank", "Trader"),
            }
            for r in raw_rankings
        ]

        my_position = None
        if user_id:
            for entry in raw_rankings:
                if entry.get("user_id") == user_id:
                    my_position = {
                        "position": entry["position"],
                        "xp": entry["xp"],
                        "rank": entry.get("rank", "Trader"),
                    }
                    break

            # If user not in top 50, estimate position
            if my_position is None and raw_rankings:
                # Calculate user's weekly XP to estimate position
                user_weekly_xp = self._get_user_weekly_xp(user_id)
                if user_weekly_xp > 0:
                    # Count how many in top 50 have more XP
                    higher = sum(1 for r in raw_rankings if r["xp"] > user_weekly_xp)
                    my_position = {
                        "position": higher + 1 if higher < len(raw_rankings) else len(raw_rankings) + 1,
                        "xp": user_weekly_xp,
                        "rank": self._get_user_rank(user_id),
                    }

        return {
            "period": period_key,
            "rankings": rankings,
            "updatedAt": updated_at,
            "myPosition": my_position,
        }

    def _get_user_weekly_xp(self, user_id: str) -> int:
        """Get XP earned by user in the current week."""
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        week_start = datetime(monday.year, monday.month, monday.day, tzinfo=UTC)

        events_col = self.db.collection(f"users/{user_id}/xp_events")
        try:
            query = events_col.where(filter=FieldFilter("timestamp", ">=", week_start))
            event_docs = list(query.stream())
        except Exception:
            event_docs = list(events_col.stream())
            event_docs = [
                e for e in event_docs
                if _ts_in_week(e.to_dict().get("timestamp") if e.to_dict() else None, week_start)
            ]

        return sum((e.to_dict() or {}).get("xp_amount", 0) for e in event_docs)

    def _get_user_rank(self, user_id: str) -> str:
        """Get user's current rank."""
        user_ref = self.db.collection("users").document(user_id)
        user_doc = user_ref.get()
        if user_doc.exists:
            return (user_doc.to_dict() or {}).get("rank", "Trader")
        return "Trader"

    # ─── Internal ───

    @staticmethod
    def _format_ts(ts: Any) -> str | None:
        if ts is None:
            return None
        if hasattr(ts, "isoformat"):
            return ts.isoformat()
        return str(ts)

    def _load_rank_config(self) -> dict[str, int] | None:
        """Load rank thresholds from Firestore config. Returns None if not found."""
        try:
            ref = self.db.collection("gamification_config").document("ranks")
            doc = ref.get()
            if doc.exists:
                data = doc.to_dict() or {}
                thresholds = data.get("thresholds")
                if isinstance(thresholds, dict) and thresholds:
                    return thresholds
        except Exception as exc:
            logger.warning("rank_config_load_failed", error=str(exc))
        return None

    def _resolve_rank(self, xp_total: int, rank_config: dict[str, int] | None) -> str:
        """Determine rank for given XP total."""
        thresholds = rank_config or DEFAULT_RANK_THRESHOLDS
        sorted_ranks = sorted(thresholds.items(), key=lambda t: t[1], reverse=True)
        for rank_name, threshold in sorted_ranks:
            if xp_total >= threshold:
                return rank_name
        # Fallback to lowest rank
        return sorted_ranks[-1][0] if sorted_ranks else "Trader"
