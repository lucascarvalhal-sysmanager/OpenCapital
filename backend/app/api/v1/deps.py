from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session, select

from app.core.database import get_session
from app.core.exceptions import AppException, ForbiddenException, UnauthorizedException
from app.core.security import decode_access_token
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_session),
) -> User:
    if credentials is None:
        raise UnauthorizedException("Authentication required")
    try:
        payload = decode_access_token(credentials.credentials)
    except ValueError as exc:
        raise UnauthorizedException("Invalid access token") from exc

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException("Invalid access token")
    token_version = payload.get("ver")
    if not isinstance(token_version, int):
        raise UnauthorizedException("Invalid access token")
    user = session.exec(select(User).where(User.id == int(user_id))).first()
    if user is None:
        raise UnauthorizedException("User not found")
    if token_version != user.auth_version:
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )
    if not user.is_active:
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )
    return user


def require_roles(*roles: str):
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise ForbiddenException("Role not authorized for this endpoint")
        return user

    return checker


def validate_csrf(request: Request) -> None:
    cookie_token = request.cookies.get("csrf_token")
    header_token = request.headers.get("x-csrf-token")
    if not cookie_token or not header_token or cookie_token != header_token:
        raise AppException(
            code="FORBIDDEN",
            detail="CSRF validation failed",
            status_code=403,
        )
