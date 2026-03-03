from collections import Counter

# NOTE: In-memory metrics — lost on process restart.
# For production SLA monitoring, integrate with Prometheus/StatsD/CloudWatch.
_webhook_metrics = Counter()


def inc_metric(name: str) -> None:
    _webhook_metrics[name] += 1


def get_metrics_snapshot() -> dict[str, int]:
    return dict(_webhook_metrics)
