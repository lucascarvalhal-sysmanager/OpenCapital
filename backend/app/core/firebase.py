from __future__ import annotations

import json
import threading

from firebase_admin import credentials, initialize_app, storage
from firebase_admin import get_app as firebase_get_app
from firebase_admin.exceptions import FirebaseError

from app.core.config import get_settings
from app.core.exceptions import AppException

_init_lock = threading.Lock()


def get_firebase_app():
    try:
        return firebase_get_app()
    except ValueError:
        pass

    with _init_lock:
        # Double-check after acquiring lock
        try:
            return firebase_get_app()
        except ValueError:
            pass

        settings = get_settings()
        if not settings.firebase_credentials_json:
            raise AppException(
                code="FIREBASE_NOT_CONFIGURED",
                detail="Firebase credentials are not configured",
                status_code=500,
            )

        try:
            service_account = json.loads(settings.firebase_credentials_json)
        except json.JSONDecodeError as exc:
            raise AppException(
                code="FIREBASE_CONFIG_INVALID",
                detail="FIREBASE_CREDENTIALS_JSON is invalid JSON",
                status_code=500,
            ) from exc

        try:
            cred = credentials.Certificate(service_account)
            options = {}
            if settings.firebase_storage_bucket:
                options["storageBucket"] = settings.firebase_storage_bucket
            return initialize_app(cred, options=options or None)
        except FirebaseError as exc:
            raise AppException(
                code="FIREBASE_INIT_FAILED",
                detail="Unable to initialize Firebase app",
                status_code=500,
            ) from exc


def get_storage_bucket():
    app = get_firebase_app()
    return storage.bucket(app=app)
