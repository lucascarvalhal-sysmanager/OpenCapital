from __future__ import annotations

import math
from datetime import UTC, datetime
from typing import Any

from firebase_admin import auth, firestore

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app
from app.core.security import ALLOWED_ROLES


class AdminUsersService:
    def __init__(self, *, db_client=None, auth_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())
        self.auth_client = auth_client or auth

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _normalize_text(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _extract_name(data: dict) -> str:
        return (
            AdminUsersService._normalize_text(data.get("user_name"))
            or AdminUsersService._normalize_text(data.get("display_name"))
            or AdminUsersService._normalize_text(data.get("name"))
            or ""
        )

    def _map_user(self, uid: str, data: dict) -> dict[str, Any]:
        return {
            "uid": uid,
            "email": self._normalize_text(data.get("email")) or "",
            "name": self._extract_name(data),
            "role": self._normalize_text(data.get("role")) or "trader",
            "trader_level": self._normalize_text(data.get("trader_level")) or "",
            "subscription_status": self._normalize_text(data.get("subscription_status")) or "",
            "is_active": data.get("is_active", True),
            "created_at": self._normalize_text(data.get("created_at")) or "",
            "updated_at": self._normalize_text(data.get("updated_at")) or "",
            "xp": data.get("xp", 0),
            "rank": self._normalize_text(data.get("rank")) or "",
        }

    def list_users(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        role: str | None = None,
        level: str | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> dict[str, Any]:
        normalized_role = self._normalize_text(role)
        normalized_level = self._normalize_text(level)
        normalized_status = self._normalize_text(status)
        normalized_search = self._normalize_text(search)
        search_lower = normalized_search.lower() if normalized_search else None

        users: list[dict[str, Any]] = []
        for snapshot in self.db.collection("users").stream():
            data = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(data, dict):
                continue

            mapped = self._map_user(snapshot.id, data)

            # Apply filters
            if normalized_role and mapped["role"] != normalized_role:
                continue
            if normalized_level and mapped["trader_level"] != normalized_level:
                continue
            if normalized_status and mapped["subscription_status"] != normalized_status:
                continue
            if search_lower:
                name_match = search_lower in mapped["name"].lower()
                email_match = search_lower in mapped["email"].lower()
                if not (name_match or email_match):
                    continue

            users.append(mapped)

        users.sort(key=lambda u: u["created_at"], reverse=True)

        total = len(users)
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
        start = (page - 1) * page_size
        items = users[start : start + page_size]

        return {
            "users": items,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": total_pages,
                "has_next": page < total_pages,
            },
        }

    def get_user(self, uid: str) -> dict[str, Any]:
        snapshot = self.db.collection("users").document(uid).get()
        if not getattr(snapshot, "exists", False):
            raise AppException(
                code="NOT_FOUND",
                detail="Usuario nao encontrado",
                status_code=404,
            )
        data = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
        if not isinstance(data, dict):
            data = {}

        mapped = self._map_user(uid, data)

        # Enrich with Firebase Auth claims
        try:
            auth_user = self.auth_client.get_user(uid)
            claims = dict(getattr(auth_user, "custom_claims", {}) or {})
            mapped["role"] = claims.get("role", mapped["role"])
            mapped["auth_subscription"] = claims.get("subscription", "")
            mapped["must_change_password"] = claims.get("must_change_password", False)
        except Exception:
            mapped["auth_subscription"] = ""
            mapped["must_change_password"] = False

        return mapped

    def update_user_role(self, uid: str, new_role: str, *, admin_uid: str) -> dict[str, Any]:
        if new_role not in ALLOWED_ROLES:
            raise AppException(
                code="VALIDATION_ERROR",
                detail=f"Role invalida. Permitidas: {', '.join(sorted(ALLOWED_ROLES))}",
                status_code=422,
                field="role",
            )

        if uid == admin_uid:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Admin nao pode alterar o proprio role",
                status_code=422,
                field="role",
            )

        # Update Firebase Auth custom claims
        try:
            auth_user = self.auth_client.get_user(uid)
        except Exception:
            raise AppException(
                code="NOT_FOUND",
                detail="Usuario nao encontrado no Firebase Auth",
                status_code=404,
            ) from None

        claims = dict(getattr(auth_user, "custom_claims", {}) or {})
        claims["role"] = new_role
        self.auth_client.set_custom_user_claims(uid, claims)

        # Update Firestore doc
        self.db.collection("users").document(uid).set(
            {"role": new_role, "updated_at": self._now_iso()},
            merge=True,
        )

        return self.get_user(uid)

    def toggle_user_status(self, uid: str, is_active: bool, *, admin_uid: str) -> dict[str, Any]:
        if uid == admin_uid:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Admin nao pode desativar a si mesmo",
                status_code=422,
                field="is_active",
            )

        snapshot = self.db.collection("users").document(uid).get()
        if not getattr(snapshot, "exists", False):
            raise AppException(
                code="NOT_FOUND",
                detail="Usuario nao encontrado",
                status_code=404,
            )

        update_data: dict[str, Any] = {
            "is_active": is_active,
            "updated_at": self._now_iso(),
        }

        # If deactivating, also revoke subscription claim
        if not is_active:
            try:
                auth_user = self.auth_client.get_user(uid)
                claims = dict(getattr(auth_user, "custom_claims", {}) or {})
                claims["subscription"] = "cancelled"
                self.auth_client.set_custom_user_claims(uid, claims)
            except Exception:
                pass
            update_data["subscription_status"] = "cancelled"

        self.db.collection("users").document(uid).set(update_data, merge=True)
        return self.get_user(uid)
