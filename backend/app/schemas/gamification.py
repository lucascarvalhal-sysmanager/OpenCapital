from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class AwardXpPayload(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    source: str = Field(min_length=1)
    action: str = Field(min_length=1)
    xp_amount: int = Field(ge=1)


class XpEventResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str
    source: str | None = None
    action: str | None = None
    xp_amount: int | None = None
    timestamp: str | None = None


class GamificationProfileResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    xp: int = 0
    rank: str = "Trader"
    next_rank_threshold: int | None = None
    xp_to_next_rank: int = 0
    rank_progress_pct: float = 0.0


class RankThreshold(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    name: str
    threshold: int = Field(ge=0)


class RankConfigResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    thresholds: dict[str, int]
    updated_at: str | None = None
    updated_by: str | None = None


class RankConfigUpdatePayload(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    thresholds: dict[str, int] = Field(min_length=1)


class StreakResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    streak: int = 0
    streak_updated: bool = False
    streak_last_date: str | None = None


class MissionCreatePayload(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    title: str = Field(min_length=1)
    description: str = Field(default="")
    xp_reward: int = Field(ge=1)
    type: str = Field(default="daily", pattern=r"^(daily|weekly)$")
    criteria: dict = Field(default_factory=dict)
    is_active: bool = True


class MissionUpdatePayload(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    title: str | None = None
    description: str | None = None
    xp_reward: int | None = Field(default=None, ge=1)
    type: str | None = Field(default=None, pattern=r"^(daily|weekly)$")
    criteria: dict | None = None
    is_active: bool | None = None


class LeaderboardEntryResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    position: int
    user_id: str
    display_name: str
    xp: int
    rank: str = "Trader"


class LeaderboardResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    period: str
    rankings: list[LeaderboardEntryResponse] = []
    updated_at: str | None = None
    my_position: dict | None = None
