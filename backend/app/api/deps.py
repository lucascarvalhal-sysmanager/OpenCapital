from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Header

from app.core.exceptions import AppException
from app.core.security import UserContext, extract_bearer_token, verify_access_token, verify_identity_token


def get_current_user(authorization: str | None = Header(default=None, alias="Authorization")) -> UserContext:
    token = extract_bearer_token(authorization)
    return verify_access_token(token)


CURRENT_USER_DEP = Depends(get_current_user)


def get_authenticated_user(authorization: str | None = Header(default=None, alias="Authorization")) -> UserContext:
    token = extract_bearer_token(authorization)
    return verify_identity_token(token)


AUTHENTICATED_USER_DEP = Depends(get_authenticated_user)


def get_optional_user(
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> UserContext | None:
    if not authorization:
        return None
    try:
        token = extract_bearer_token(authorization)
        return verify_access_token(token)
    except Exception:
        return None


def require_active_subscription(user: UserContext = CURRENT_USER_DEP) -> UserContext:
    if user.role == "trader" and user.subscription != "active":
        raise AppException(
            code="SUBSCRIPTION_REQUIRED",
            detail="Active subscription required",
            status_code=403,
        )
    return user


ACTIVE_SUBSCRIPTION_DEP = Depends(require_active_subscription)


def require_role(*allowed_roles: str) -> Callable[[UserContext], UserContext]:
    normalized_roles = set(allowed_roles)

    def _validator(user: UserContext = CURRENT_USER_DEP) -> UserContext:
        if user.role not in normalized_roles:
            raise AppException(code="FORBIDDEN", detail="Role is not allowed", status_code=403)
        return user

    return _validator
