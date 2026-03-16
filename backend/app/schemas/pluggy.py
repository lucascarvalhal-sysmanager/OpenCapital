from __future__ import annotations

from pydantic import BaseModel


class ConnectTokenResponse(BaseModel):
    accessToken: str


class RegisterItemRequest(BaseModel):
    itemId: str


class PluggyItemResponse(BaseModel):
    item_id: str
    institution_name: str
    institution_logo: str | None = None
    connector_id: int
    status: str
    pluggy_status: str | None = None
    connected_at: str
    last_sync_at: str | None = None
    disconnected_at: str | None = None
    error_message: str | None = None


class PluggyItemListResponse(BaseModel):
    items: list[PluggyItemResponse]


class SyncResultResponse(BaseModel):
    investments_count: int
    transactions_count: int
    status: str


class SyncAllResultResponse(BaseModel):
    users_processed: int
    items_synced: int
    items_errored: int
