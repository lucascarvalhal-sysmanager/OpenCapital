from __future__ import annotations

from dataclasses import dataclass

from firebase_admin import auth

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

ALLOWED_ROLES = {"trader", "operador", "admin", "suporte"}


@dataclass(slots=True)
class UserContext:
    uid: str
    email: str | None
    role: str
    subscription: str | None
    must_change_password: bool
    claims: dict


def extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise AppException(code="UNAUTHORIZED", detail="Missing Authorization header", status_code=401)

    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1]:
        raise AppException(code="UNAUTHORIZED", detail="Invalid Bearer token format", status_code=401)

    return parts[1]


def verify_access_token(token: str) -> UserContext:
    get_firebase_app()
    try:
        claims = auth.verify_id_token(token, check_revoked=True)
    except (auth.InvalidIdTokenError, auth.RevokedIdTokenError):
        raise AppException(code="UNAUTHORIZED", detail="Invalid or revoked token", status_code=401) from None
    except Exception:
        raise AppException(code="UNAUTHORIZED", detail="Token verification failed", status_code=401) from None

    uid = claims.get("uid") or claims.get("user_id")
    role = claims.get("role")
    if not uid or not role:
        raise AppException(code="UNAUTHORIZED", detail="Token missing required claims", status_code=401)
    if role not in ALLOWED_ROLES:
        raise AppException(code="FORBIDDEN", detail="Unsupported role", status_code=403)

    subscription = claims.get("subscription")
    if subscription == "cancelled":
        raise AppException(code="FORBIDDEN", detail="Subscription is cancelled", status_code=403)

    return UserContext(
        uid=uid,
        email=claims.get("email"),
        role=role,
        subscription=subscription,
        must_change_password=bool(claims.get("must_change_password", False)),
        claims=claims,
    )


def verify_identity_token(token: str) -> UserContext:
    get_firebase_app()
    try:
        claims = auth.verify_id_token(token, check_revoked=True)
    except (auth.InvalidIdTokenError, auth.RevokedIdTokenError):
        raise AppException(code="UNAUTHORIZED", detail="Invalid or revoked token", status_code=401) from None
    except Exception:
        raise AppException(code="UNAUTHORIZED", detail="Token verification failed", status_code=401) from None

    uid = claims.get("uid") or claims.get("user_id")
    if not uid:
        raise AppException(code="UNAUTHORIZED", detail="Token missing user identifier", status_code=401)

    return UserContext(
        uid=uid,
        email=claims.get("email"),
        role=claims.get("role", "trader"),
        subscription=claims.get("subscription"),
        must_change_password=bool(claims.get("must_change_password", False)),
        claims=claims,
    )
