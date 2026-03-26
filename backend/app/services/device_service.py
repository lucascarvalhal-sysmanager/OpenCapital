from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime

import structlog

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

logger = structlog.get_logger("device_service")

MAX_AUTHORIZED_DEVICES = 2
DEVICES_SUBCOLLECTION = "devices"


@dataclass(slots=True)
class DeviceInfo:
    device_id: str
    device_name: str
    device_fingerprint: str
    user_agent: str
    ip_address: str
    is_authorized: bool
    last_seen_at: str
    created_at: str


@dataclass(slots=True)
class DeviceCheckResult:
    status: str  # "known", "registered", "blocked"
    device: DeviceInfo | None = None
    devices: list[DeviceInfo] = field(default_factory=list)
    message: str | None = None


def generate_fingerprint(user_agent: str, device_id: str) -> str:
    raw = f"{user_agent}|{device_id}"
    return hashlib.sha256(raw.encode()).hexdigest()


def parse_device_name(user_agent: str) -> str:
    browser = "Navegador"
    if "Edg" in user_agent:
        browser = "Edge"
    elif "Chrome" in user_agent:
        browser = "Chrome"
    elif "Firefox" in user_agent:
        browser = "Firefox"
    elif "Safari" in user_agent:
        browser = "Safari"

    os_name = "OS"
    if "Windows" in user_agent:
        os_name = "Windows"
    elif "iPhone" in user_agent:
        os_name = "iPhone"
    elif "iPad" in user_agent:
        os_name = "iPad"
    elif re.search(r"Macintosh|Mac OS", user_agent):
        os_name = "Mac"
    elif "Android" in user_agent:
        os_name = "Android"
    elif "Linux" in user_agent:
        os_name = "Linux"

    return f"{browser} - {os_name}"


def _doc_to_device_info(doc_id: str, data: dict) -> DeviceInfo:
    return DeviceInfo(
        device_id=doc_id,
        device_name=data.get("deviceName", ""),
        device_fingerprint=data.get("deviceFingerprint", ""),
        user_agent=data.get("userAgent", ""),
        ip_address=data.get("ipAddress", ""),
        is_authorized=data.get("isAuthorized", True),
        last_seen_at=data.get("lastSeenAt", ""),
        created_at=data.get("createdAt", ""),
    )


class DeviceService:
    def __init__(
        self,
        *,
        settings: Settings | None = None,
        db_client=None,
        sendgrid_service=None,
    ) -> None:
        from firebase_admin import firestore

        from app.services.sendgrid_service import SendGridService

        self._settings = settings or get_settings()
        if not db_client:
            get_firebase_app()
        self._db = db_client or firestore.client()
        self._sendgrid = sendgrid_service or SendGridService(settings=self._settings)

    def _devices_ref(self, user_id: str):
        return self._db.collection("users").document(user_id).collection(DEVICES_SUBCOLLECTION)

    def check_device(
        self,
        user_id: str,
        device_id: str,
        user_agent: str,
        ip_address: str,
        user_email: str | None = None,
        user_name: str | None = None,
    ) -> DeviceCheckResult:
        fingerprint = generate_fingerprint(user_agent, device_id)
        devices_ref = self._devices_ref(user_id)

        # Check all authorized devices
        docs = list(devices_ref.where("isAuthorized", "==", True).stream())
        authorized = [(d.id, d.to_dict()) for d in docs]

        # Check for known device
        for doc_id, data in authorized:
            if data.get("deviceFingerprint") == fingerprint:
                now = datetime.now(UTC).isoformat()
                devices_ref.document(doc_id).update({
                    "lastSeenAt": now,
                    "ipAddress": ip_address,
                })
                data["lastSeenAt"] = now
                data["ipAddress"] = ip_address
                logger.info("device_known", user_id=user_id, device_id=doc_id)
                return DeviceCheckResult(
                    status="known",
                    device=_doc_to_device_info(doc_id, data),
                )

        # New device — check limit
        if len(authorized) >= MAX_AUTHORIZED_DEVICES:
            logger.warning("device_limit_reached", user_id=user_id, count=len(authorized))
            return DeviceCheckResult(
                status="blocked",
                devices=[_doc_to_device_info(d_id, d_data) for d_id, d_data in authorized],
                message=(
                    "Limite de dispositivos atingido (2/2). "
                    "Remova um dispositivo em Perfil > Dispositivos para continuar."
                ),
            )

        # Register new device
        device_name = parse_device_name(user_agent)
        now = datetime.now(UTC).isoformat()
        new_data = {
            "deviceName": device_name,
            "deviceFingerprint": fingerprint,
            "userAgent": user_agent,
            "ipAddress": ip_address,
            "isAuthorized": True,
            "lastSeenAt": now,
            "createdAt": now,
        }
        new_ref = devices_ref.document()
        new_ref.set(new_data)
        logger.info("device_registered", user_id=user_id, device_id=new_ref.id, device_name=device_name)

        # Send alert email (graceful degradation)
        try:
            if user_email:
                self._sendgrid.send_device_alert_email(
                    email=user_email,
                    device_name=device_name,
                    user_name=user_name,
                )
        except Exception:
            logger.warning("device_alert_email_failed", user_id=user_id)

        return DeviceCheckResult(
            status="registered",
            device=_doc_to_device_info(new_ref.id, new_data),
        )

    def list_devices(self, user_id: str) -> list[DeviceInfo]:
        devices_ref = self._devices_ref(user_id)
        docs = devices_ref.order_by("lastSeenAt", direction="DESCENDING").stream()
        return [_doc_to_device_info(d.id, d.to_dict()) for d in docs]

    def revoke_device(
        self,
        user_id: str,
        device_id: str,
        current_device_fingerprint: str,
    ) -> None:
        devices_ref = self._devices_ref(user_id)
        doc_ref = devices_ref.document(device_id)
        doc = doc_ref.get()
        if not doc.exists:
            raise AppException(
                code="DEVICE_NOT_FOUND",
                detail="Dispositivo nao encontrado",
                status_code=404,
            )

        data = doc.to_dict()
        if data.get("deviceFingerprint") == current_device_fingerprint:
            raise AppException(
                code="CANNOT_REVOKE_CURRENT_DEVICE",
                detail="Nao e possivel revogar o dispositivo atual",
                status_code=400,
            )

        doc_ref.delete()
        logger.info("device_revoked", user_id=user_id, device_id=device_id)
