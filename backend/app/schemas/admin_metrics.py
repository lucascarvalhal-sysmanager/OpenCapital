from __future__ import annotations

from pydantic import BaseModel


class TimeSeriesPoint(BaseModel):
    date: str
    value: float


class MetricValue(BaseModel):
    current: float
    previous: float
    change_pct: float | None = None
    series: list[TimeSeriesPoint] = []


class AlertItem(BaseModel):
    metric_key: str
    severity: str
    current_value: float
    threshold_value: float
    operator: str
    message: str


class MetricsResponse(BaseModel):
    mrr: MetricValue
    churn: MetricValue
    active_subscribers: MetricValue
    dau: MetricValue
    mau: MetricValue
    engagement: MetricValue
    period: str
    alerts: list[AlertItem] = []
