import json


def canonical_payload(payload: dict) -> str:
    """Serialização canônica determinística para hashing e assinatura de webhooks."""
    return json.dumps(payload, separators=(",", ":"), sort_keys=True)
