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


class InvestmentResponse(BaseModel):
    investment_id: str
    item_id: str
    name: str
    type: str
    subtype: str | None = None
    amount: float = 0
    balance: float = 0
    amount_original: float | None = None
    amount_profit: float | None = None
    currency_code: str = "BRL"
    value: float | None = None
    quantity: float | None = None
    rate: float | None = None
    rate_type: str | None = None
    annual_rate: float | None = None
    status: str = "ACTIVE"
    due_date: str | None = None
    issuer: str | None = None
    institution_name: str | None = None
    last_sync_at: str | None = None


class InvestmentListResponse(BaseModel):
    investments: list[InvestmentResponse]


class TransactionResponse(BaseModel):
    transaction_id: str
    investment_id: str
    item_id: str
    type: str
    amount: float = 0
    date: str = ""
    trade_date: str | None = None
    quantity: float | None = None
    value: float | None = None
    description: str | None = None


class TransactionListResponse(BaseModel):
    transactions: list[TransactionResponse]


class PortfolioTypeBreakdown(BaseModel):
    type: str
    label: str
    balance: float
    count: int


class PortfolioSummaryResponse(BaseModel):
    total_balance: float
    by_type: list[PortfolioTypeBreakdown]
    institutions_count: int
    investments_count: int
