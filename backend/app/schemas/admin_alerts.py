from __future__ import annotations

from pydantic import BaseModel, Field


class AlertItem(BaseModel):
    metric_key: str
    severity: str = Field(..., description="warning | critical")
    current_value: float
    threshold_value: float
    operator: str = Field(..., description="gt | lt")
    message: str


class AlertRecord(BaseModel):
    id: str
    metric_key: str
    severity: str
    current_value: float
    threshold_value: float
    operator: str
    message: str
    triggered_at: str
    status: str = Field(..., description="active | acknowledged")
    acknowledged_by: str | None = None
    acknowledged_at: str | None = None


class AlertsListResponse(BaseModel):
    alerts: list[AlertRecord]
    pagination: dict


class ThresholdConfig(BaseModel):
    operator: str = Field(..., description="gt | lt")
    value: float
    severity: str = Field(..., description="warning | critical")
    enabled: bool = True


class AlertConfigResponse(BaseModel):
    thresholds: dict[str, ThresholdConfig]


class AlertConfigPayload(BaseModel):
    thresholds: dict[str, ThresholdConfig]
