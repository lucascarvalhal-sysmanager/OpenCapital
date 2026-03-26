from __future__ import annotations

from pydantic import BaseModel


class DeviceCheckRequest(BaseModel):
    device_id: str
    user_agent: str


class DeviceOut(BaseModel):
    device_id: str
    device_name: str
    last_seen_at: str
    created_at: str
    is_current: bool = False
