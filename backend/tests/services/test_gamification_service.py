"""Tests for gamification service — XP engine, rank system, streaks, and missions."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from app.services.gamification_service import GamificationService


# ─── Fake Firestore helpers ───


class FakeDocSnapshot:
    def __init__(self, data: dict[str, Any] | None = None, doc_id: str = "doc-1"):
        self.exists = data is not None
        self.id = doc_id
        self._data = data

    def to_dict(self) -> dict[str, Any] | None:
        return self._data


class FakeDocRef:
    def __init__(self, doc_id: str = "doc-1"):
        self.id = doc_id
        self._data: dict[str, Any] = {}
        self._stored: dict[str, Any] | None = None
        self._updates: list[dict[str, Any]] = []

    def get(self) -> FakeDocSnapshot:
        return FakeDocSnapshot(self._stored, self.id)

    def set(self, data: dict[str, Any], **kwargs) -> None:
        self._data = data
        if self._stored is not None:
            self._stored.update(data)
        else:
            self._stored = dict(data)

    def update(self, data: dict[str, Any]) -> None:
        self._updates.append(data)
        if self._stored:
            self._stored.update(data)

    def delete(self) -> None:
        self._stored = None


class FakeQuery:
    def __init__(self, docs: list[FakeDocSnapshot]):
        self._docs = docs
        self._limit_val: int | None = None

    def order_by(self, *args, **kwargs):
        return self

    def limit(self, n: int):
        self._limit_val = n
        return self

    def start_after(self, snapshot):
        return self

    def where(self, *args, **kwargs):
        # Return self to allow chaining; tests control docs directly
        return self

    def stream(self):
        if self._limit_val is not None:
            return self._docs[: self._limit_val]
        return self._docs


class FakeCollection:
    def __init__(self):
        self._doc_refs: dict[str, FakeDocRef] = {}
        self._subcollection_docs: list[FakeDocSnapshot] = []
        self._auto_id_counter = 0

    def document(self, doc_id: str | None = None):
        if doc_id is None:
            self._auto_id_counter += 1
            doc_id = f"auto-{self._auto_id_counter}"
        if doc_id not in self._doc_refs:
            self._doc_refs[doc_id] = FakeDocRef(doc_id)
        return self._doc_refs[doc_id]

    def stream(self):
        """Stream all stored docs in this collection."""
        results = []
        for doc_id, ref in self._doc_refs.items():
            if ref._stored is not None:
                results.append(FakeDocSnapshot(ref._stored, doc_id))
        # Also include subcollection_docs for backward compat
        results.extend(self._subcollection_docs)
        return results

    def order_by(self, *args, **kwargs):
        return FakeQuery(self._subcollection_docs)

    def where(self, *args, **kwargs):
        return FakeQuery(self._subcollection_docs)

    def limit(self, n: int):
        return FakeQuery(self._subcollection_docs).limit(n)


class FakeDB:
    def __init__(self):
        self._collections: dict[str, FakeCollection] = {}

    def collection(self, name: str):
        if name not in self._collections:
            self._collections[name] = FakeCollection()
        return self._collections[name]


# ─── Fixtures ───


@pytest.fixture
def db():
    return FakeDB()


@pytest.fixture
def service(db):
    return GamificationService(db_client=db)


# ─── Task 1.2: award_xp ───


class TestAwardXp:
    def test_creates_xp_event_and_updates_total(self, db, service):
        # Prepare user doc with initial xp=80, rank=Trader
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {"xp": 80, "rank": "Trader"}

        result = service.award_xp(
            user_id="user-1",
            source="platform",
            action="daily_login",
            xp_amount=20,
        )

        assert result["xp_awarded"] == 20
        assert result["xp_total"] == 100
        assert result["rank_up"] is True
        assert result["new_rank"] == "Analista"

    def test_no_rank_up_when_below_threshold(self, db, service):
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {"xp": 50, "rank": "Trader"}

        result = service.award_xp(
            user_id="user-1",
            source="platform",
            action="daily_login",
            xp_amount=10,
        )

        assert result["xp_awarded"] == 10
        assert result["xp_total"] == 60
        assert result["rank_up"] is False
        assert result["rank"] == "Trader"

    def test_rank_up_at_exact_threshold(self, db, service):
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {"xp": 90, "rank": "Trader"}

        result = service.award_xp(
            user_id="user-1",
            source="platform",
            action="daily_login",
            xp_amount=10,
        )

        assert result["xp_total"] == 100
        assert result["rank_up"] is True
        assert result["new_rank"] == "Analista"

    def test_multiple_rank_up(self, db, service):
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {"xp": 90, "rank": "Trader"}

        result = service.award_xp(
            user_id="user-1",
            source="platform",
            action="bonus",
            xp_amount=500,
        )

        assert result["xp_total"] == 590
        assert result["rank_up"] is True
        assert result["new_rank"] == "Estrategista"

    def test_new_user_without_prior_xp(self, db, service):
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {}

        result = service.award_xp(
            user_id="user-1",
            source="platform",
            action="daily_login",
            xp_amount=10,
        )

        assert result["xp_total"] == 10
        assert result["rank"] == "Trader"
        assert result["rank_up"] is False

    def test_rejects_zero_xp(self, service):
        with pytest.raises(ValueError, match="xp_amount"):
            service.award_xp(
                user_id="user-1",
                source="platform",
                action="daily_login",
                xp_amount=0,
            )

    def test_rejects_negative_xp(self, service):
        with pytest.raises(ValueError, match="xp_amount"):
            service.award_xp(
                user_id="user-1",
                source="platform",
                action="daily_login",
                xp_amount=-5,
            )

    def test_rejects_empty_source(self, service):
        with pytest.raises(ValueError, match="source"):
            service.award_xp(
                user_id="user-1",
                source="",
                action="daily_login",
                xp_amount=10,
            )

    def test_rejects_empty_action(self, service):
        with pytest.raises(ValueError, match="action"):
            service.award_xp(
                user_id="user-1",
                source="platform",
                action="",
                xp_amount=10,
            )

    def test_rejects_empty_user_id(self, service):
        with pytest.raises(ValueError, match="user_id"):
            service.award_xp(
                user_id="",
                source="platform",
                action="daily_login",
                xp_amount=10,
            )


# ─── Task 1.3/1.4: _resolve_rank and _load_rank_config ───


class TestResolveRank:
    def test_uses_default_thresholds_when_config_missing(self, db, service):
        rank = service._resolve_rank(0, None)
        assert rank == "Trader"

    def test_resolves_analista(self, db, service):
        rank = service._resolve_rank(100, None)
        assert rank == "Analista"

    def test_resolves_estrategista(self, db, service):
        rank = service._resolve_rank(500, None)
        assert rank == "Estrategista"

    def test_resolves_mestre(self, db, service):
        rank = service._resolve_rank(2000, None)
        assert rank == "Mestre"

    def test_uses_custom_config(self, db, service):
        custom = {"Novato": 0, "Veterano": 50}
        rank = service._resolve_rank(60, custom)
        assert rank == "Veterano"

    def test_loads_config_from_firestore(self, db, service):
        config_ref = db.collection("gamification_config").document("ranks")
        config_ref._stored = {
            "thresholds": {"Trader": 0, "Analista": 200, "Estrategista": 800, "Mestre": 3000}
        }

        config = service._load_rank_config()
        assert config["Analista"] == 200


# ─── Task 1.5: get_profile ───


class TestGetProfile:
    def test_returns_profile_with_progression(self, db, service):
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {"xp": 150, "rank": "Analista"}

        profile = service.get_profile(user_id="user-1")

        assert profile["xp"] == 150
        assert profile["rank"] == "Analista"
        assert profile["next_rank_threshold"] == 500
        assert profile["xp_to_next_rank"] == 350
        assert profile["rank_progress_pct"] == pytest.approx(12.5)

    def test_returns_profile_for_max_rank(self, db, service):
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {"xp": 5000, "rank": "Mestre"}

        profile = service.get_profile(user_id="user-1")

        assert profile["xp"] == 5000
        assert profile["rank"] == "Mestre"
        assert profile["next_rank_threshold"] is None
        assert profile["xp_to_next_rank"] == 0
        assert profile["rank_progress_pct"] == 100.0

    def test_returns_profile_for_new_user(self, db, service):
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {}

        profile = service.get_profile(user_id="user-1")

        assert profile["xp"] == 0
        assert profile["rank"] == "Trader"
        assert profile["next_rank_threshold"] == 100
        assert profile["xp_to_next_rank"] == 100
        assert profile["rank_progress_pct"] == 0.0

    def test_raises_for_missing_user(self, db, service):
        # user doc doesn't exist
        with pytest.raises(Exception):
            service.get_profile(user_id="nonexistent")


# ─── Task 1.6: list_xp_events ───


class TestListXpEvents:
    def test_returns_paginated_events(self, db, service):
        user_col = db.collection("users").document("user-1")
        user_col._stored = {}
        # Simulate subcollection with docs
        xp_col = db.collection("users/user-1/xp_events")
        xp_col._subcollection_docs = [
            FakeDocSnapshot({"source": "platform", "action": "daily_login", "xp_amount": 10, "timestamp": "2026-03-10T10:00:00Z"}, f"ev-{i}")
            for i in range(5)
        ]

        result = service.list_xp_events(user_id="user-1", page_size=3)

        assert len(result["items"]) == 3
        assert result["has_next"] is True

    def test_returns_empty_for_no_events(self, db, service):
        result = service.list_xp_events(user_id="user-1", page_size=10)

        assert result["items"] == []
        assert result["has_next"] is False


# ─── Streak tests ───


class TestCheckStreak:
    def test_increments_on_consecutive_day(self, db, service):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {"streak": 5, "streak_last_date": yesterday}

        result = service.check_streak(user_id="user-1")

        assert result["streak"] == 6
        assert result["streak_updated"] is True
        assert result["streak_last_date"] == date.today().isoformat()

    def test_resets_after_gap(self, db, service):
        two_days_ago = (date.today() - timedelta(days=2)).isoformat()
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {"streak": 5, "streak_last_date": two_days_ago}

        result = service.check_streak(user_id="user-1")

        assert result["streak"] == 1
        assert result["streak_updated"] is True

    def test_no_change_if_already_today(self, db, service):
        today = date.today().isoformat()
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {"streak": 5, "streak_last_date": today}

        result = service.check_streak(user_id="user-1")

        assert result["streak"] == 5
        assert result["streak_updated"] is False

    def test_new_user_gets_streak_1(self, db, service):
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {}

        result = service.check_streak(user_id="user-1")

        assert result["streak"] == 1
        assert result["streak_updated"] is True


# ─── Mission CRUD tests ───


class TestMissionCrud:
    def test_create_mission(self, db, service):
        result = service.create_mission(
            payload={"title": "Login diario", "xp_reward": 10, "type": "daily"},
            user_uid="admin-1",
        )

        assert result["title"] == "Login diario"
        assert result["xp_reward"] == 10
        assert "id" in result

    def test_list_missions_filters_by_type(self, db, service):
        # Create two missions: daily and weekly
        daily_ref = db.collection("gamification_missions").document("m-daily")
        daily_ref._stored = {"title": "Daily", "type": "daily", "is_active": True, "xp_reward": 10}
        weekly_ref = db.collection("gamification_missions").document("m-weekly")
        weekly_ref._stored = {"title": "Weekly", "type": "weekly", "is_active": True, "xp_reward": 50}

        result = service.list_missions(mission_type="daily")

        assert len(result) == 1
        assert result[0]["title"] == "Daily"

    def test_list_missions_excludes_inactive(self, db, service):
        active_ref = db.collection("gamification_missions").document("m-active")
        active_ref._stored = {"title": "Active", "type": "daily", "is_active": True, "xp_reward": 10}
        inactive_ref = db.collection("gamification_missions").document("m-inactive")
        inactive_ref._stored = {"title": "Inactive", "type": "daily", "is_active": False, "xp_reward": 10}

        result = service.list_missions()

        assert len(result) == 1
        assert result[0]["title"] == "Active"

    def test_list_all_missions_includes_inactive(self, db, service):
        active_ref = db.collection("gamification_missions").document("m-active")
        active_ref._stored = {"title": "Active", "type": "daily", "is_active": True, "xp_reward": 10}
        inactive_ref = db.collection("gamification_missions").document("m-inactive")
        inactive_ref._stored = {"title": "Inactive", "type": "daily", "is_active": False, "xp_reward": 10}

        result = service.list_all_missions()

        assert len(result) == 2

    def test_update_mission(self, db, service):
        ref = db.collection("gamification_missions").document("m-1")
        ref._stored = {"title": "Old", "type": "daily", "is_active": True, "xp_reward": 10}

        result = service.update_mission(
            mission_id="m-1",
            payload={"title": "New Title", "xp_reward": 20},
            user_uid="admin-1",
        )

        assert result["title"] == "New Title"
        assert result["xp_reward"] == 20

    def test_update_nonexistent_mission_raises(self, db, service):
        from app.core.exceptions import AppException

        with pytest.raises(AppException):
            service.update_mission(mission_id="nonexistent", payload={"title": "X"}, user_uid="admin-1")

    def test_delete_mission(self, db, service):
        ref = db.collection("gamification_missions").document("m-1")
        ref._stored = {"title": "To delete", "type": "daily", "is_active": True, "xp_reward": 10}

        service.delete_mission(mission_id="m-1")

        assert ref._stored is None

    def test_delete_nonexistent_mission_raises(self, db, service):
        from app.core.exceptions import AppException

        with pytest.raises(AppException):
            service.delete_mission(mission_id="nonexistent")


# ─── Mission progress tests ───


class TestCompleteMission:
    def test_completes_mission_and_awards_xp(self, db, service):
        # Setup mission
        mission_ref = db.collection("gamification_missions").document("m-1")
        mission_ref._stored = {"title": "Daily Login", "xp_reward": 25, "is_active": True, "type": "daily"}

        # Setup user
        user_ref = db.collection("users").document("user-1")
        user_ref._stored = {"xp": 50, "rank": "Trader"}

        result = service.complete_mission(user_id="user-1", mission_id="m-1")

        assert result["already_completed"] is False
        assert result["xp_earned"] == 25
        assert result["xp_result"]["xp_total"] == 75

    def test_rejects_duplicate_completion(self, db, service):
        mission_ref = db.collection("gamification_missions").document("m-1")
        mission_ref._stored = {"title": "Daily Login", "xp_reward": 25, "is_active": True, "type": "daily"}

        # Already completed
        progress_ref = db.collection("users/user-1/gamification_progress").document("m-1")
        progress_ref._stored = {"mission_id": "m-1", "completed": True, "xp_earned": 25}

        result = service.complete_mission(user_id="user-1", mission_id="m-1")

        assert result["already_completed"] is True

    def test_rejects_nonexistent_mission(self, db, service):
        from app.core.exceptions import AppException

        with pytest.raises(AppException):
            service.complete_mission(user_id="user-1", mission_id="nonexistent")

    def test_rejects_inactive_mission(self, db, service):
        from app.core.exceptions import AppException

        mission_ref = db.collection("gamification_missions").document("m-1")
        mission_ref._stored = {"title": "Old", "xp_reward": 10, "is_active": False, "type": "daily"}

        with pytest.raises(AppException):
            service.complete_mission(user_id="user-1", mission_id="m-1")


# ─── Leaderboard ───


class TestRecalculateLeaderboard:
    def test_recalculates_and_saves_rankings(self, db, service):
        """Recalculate builds rankings from users with weekly XP events."""
        # Setup 3 users with xp > 0
        for uid, xp, name in [("u-a", 200, "Alice"), ("u-b", 100, "Bob"), ("u-c", 50, "Charlie")]:
            user_ref = db.collection("users").document(uid)
            user_ref._stored = {"xp": xp, "rank": "Trader", "display_name": name}

            # Add XP events in subcollection
            events_col = db.collection(f"users/{uid}/xp_events")
            events_col._subcollection_docs.append(
                FakeDocSnapshot({"xp_amount": xp, "timestamp": None}, f"ev-{uid}")
            )

        result = service.recalculate_leaderboard(period_type="weekly")

        assert result["entries_count"] == 3
        assert result["rankings"][0]["user_id"] == "u-a"
        assert result["rankings"][0]["xp"] == 200
        assert result["rankings"][0]["position"] == 1
        assert result["rankings"][1]["user_id"] == "u-b"
        assert result["rankings"][1]["position"] == 2
        assert result["rankings"][2]["user_id"] == "u-c"
        assert result["rankings"][2]["position"] == 3
        assert "period" in result

    def test_limits_to_top_50(self, db, service):
        """Leaderboard only keeps top 50 entries."""
        for i in range(60):
            uid = f"u-{i:03d}"
            user_ref = db.collection("users").document(uid)
            user_ref._stored = {"xp": 100 - i, "rank": "Trader", "display_name": f"User {i}"}

            events_col = db.collection(f"users/{uid}/xp_events")
            events_col._subcollection_docs.append(
                FakeDocSnapshot({"xp_amount": 100 - i, "timestamp": None}, f"ev-{uid}")
            )

        result = service.recalculate_leaderboard(period_type="weekly")
        assert result["entries_count"] == 50
        assert len(result["rankings"]) == 50

    def test_skips_users_with_zero_xp(self, db, service):
        """Users with xp=0 are excluded from leaderboard."""
        user_ref = db.collection("users").document("u-zero")
        user_ref._stored = {"xp": 0, "rank": "Trader", "display_name": "Zero"}

        result = service.recalculate_leaderboard(period_type="weekly")
        assert result["entries_count"] == 0
        assert result["rankings"] == []

    def test_empty_when_no_users(self, db, service):
        """Leaderboard is empty when no users exist."""
        result = service.recalculate_leaderboard(period_type="weekly")
        assert result["entries_count"] == 0
        assert result["rankings"] == []

    def test_period_key_format(self, db, service):
        """Period key follows weekly-YYYY-WNN format."""
        result = service.recalculate_leaderboard(period_type="weekly")
        assert result["period"].startswith("weekly-")
        assert "-W" in result["period"]


class TestGetLeaderboard:
    def test_returns_existing_leaderboard(self, db, service):
        """Returns saved leaderboard data."""
        today = date.today()
        iso = today.isocalendar()
        period_key = f"weekly-{iso.year}-W{iso.week:02d}"

        lb_ref = db.collection("leaderboard").document(period_key)
        lb_ref._stored = {
            "period": period_key,
            "rankings": [
                {"user_id": "u-1", "display_name": "Alice", "xp": 200, "rank": "Analista", "position": 1},
                {"user_id": "u-2", "display_name": "Bob", "xp": 150, "rank": "Trader", "position": 2},
            ],
            "updated_at": "2026-03-10T10:00:00Z",
        }

        result = service.get_leaderboard(period_type="weekly")
        assert result["period"] == period_key
        assert len(result["rankings"]) == 2
        assert result["rankings"][0]["userId"] == "u-1"
        assert result["rankings"][0]["displayName"] == "Alice"

    def test_returns_empty_when_no_leaderboard(self, db, service):
        """Returns empty rankings when no leaderboard exists."""
        result = service.get_leaderboard(period_type="weekly")
        assert result["rankings"] == []
        assert result["myPosition"] is None

    def test_includes_my_position_in_top_50(self, db, service):
        """Finds trader's position when they are in the top 50."""
        today = date.today()
        iso = today.isocalendar()
        period_key = f"weekly-{iso.year}-W{iso.week:02d}"

        lb_ref = db.collection("leaderboard").document(period_key)
        lb_ref._stored = {
            "period": period_key,
            "rankings": [
                {"user_id": "u-1", "display_name": "Alice", "xp": 200, "rank": "Analista", "position": 1},
                {"user_id": "u-me", "display_name": "Me", "xp": 100, "rank": "Trader", "position": 2},
            ],
            "updated_at": None,
        }

        result = service.get_leaderboard(period_type="weekly", user_id="u-me")
        assert result["myPosition"] is not None
        assert result["myPosition"]["position"] == 2
        assert result["myPosition"]["xp"] == 100

    def test_my_position_none_when_user_not_found_and_no_xp(self, db, service):
        """myPosition is None when user has no weekly XP and is not in rankings."""
        today = date.today()
        iso = today.isocalendar()
        period_key = f"weekly-{iso.year}-W{iso.week:02d}"

        lb_ref = db.collection("leaderboard").document(period_key)
        lb_ref._stored = {
            "period": period_key,
            "rankings": [
                {"user_id": "u-1", "display_name": "Alice", "xp": 200, "rank": "Analista", "position": 1},
            ],
            "updated_at": None,
        }

        result = service.get_leaderboard(period_type="weekly", user_id="u-nobody")
        assert result["myPosition"] is None
