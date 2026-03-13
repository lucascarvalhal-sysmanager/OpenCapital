"""Service for persisting and retrieving agent flow results per user."""
from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
from typing import Any

import structlog
from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from app.core.firebase import get_firebase_app, get_storage_bucket

logger = structlog.get_logger("flow_result_service")

_MAX_INPUT_LENGTH = 500
_SIGNED_URL_EXPIRATION_MINUTES = 30
_DEFAULT_PAGE_SIZE = 10
_MAX_PAGE_SIZE = 50


def _truncate(value: str, max_length: int = _MAX_INPUT_LENGTH) -> str:
    if len(value) <= max_length:
        return value
    return value[:max_length] + "...[truncado]"


class FlowResultService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    def save_result(
        self,
        *,
        user_id: str,
        agent_slug: str,
        agent_name: str,
        user_input: str,
        result_kind: str,
        result_data: Any,
        renderer_key: str | None = None,
        duration_ms: int | None = None,
        request_id: str | None = None,
        image_base64: str | None = None,
    ) -> str:
        """Persist a successful flow result and optional image. Returns result_id."""
        ref = self.db.collection("flow_results").document()
        result_id = ref.id

        doc: dict[str, Any] = {
            "id": result_id,
            "userId": user_id,
            "agentSlug": agent_slug,
            "agentName": agent_name,
            "input": _truncate(str(user_input or "")),
            "resultKind": result_kind,
            "resultData": result_data,
            "rendererKey": renderer_key,
            "durationMs": duration_ms,
            "requestId": request_id,
            "createdAt": firestore.SERVER_TIMESTAMP,
        }

        image_path: str | None = None
        if image_base64:
            image_path = self._upload_image(
                user_id=user_id,
                result_id=result_id,
                image_base64=image_base64,
            )
            if image_path:
                doc["imageStoragePath"] = image_path

        ref.set(doc)

        logger.info(
            "flow_result_saved",
            result_id=result_id,
            agent_slug=agent_slug,
            user_id=user_id,
            has_image=bool(image_path),
        )
        return result_id

    def list_results(
        self,
        *,
        user_id: str,
        agent_slug: str,
        page: int = 1,
        page_size: int = _DEFAULT_PAGE_SIZE,
    ) -> dict[str, Any]:
        """List flow results for a user+agent, paginated, newest first."""
        page_size = min(max(page_size, 1), _MAX_PAGE_SIZE)
        page = max(page, 1)
        offset = (page - 1) * page_size

        query = (
            self.db.collection("flow_results")
            .where(filter=FieldFilter("userId", "==", user_id))
            .where(filter=FieldFilter("agentSlug", "==", agent_slug))
            .order_by("createdAt", direction=firestore.Query.DESCENDING)
        )

        # Fetch one extra to determine has_next
        docs = list(query.offset(offset).limit(page_size + 1).stream())
        has_next = len(docs) > page_size
        docs = docs[:page_size]

        items = []
        for doc in docs:
            data = doc.to_dict() or {}
            item = self._to_response(data)
            items.append(item)

        return {
            "items": items,
            "page": page,
            "page_size": page_size,
            "has_next": has_next,
        }

    def submit_feedback(
        self,
        *,
        result_id: str,
        user_id: str,
        outcome: str,
        rating: int,
        comment: str = "",
    ) -> dict[str, Any]:
        """Submit feedback on a flow result. Returns the saved feedback."""
        ref = self.db.collection("flow_results").document(result_id)
        doc = ref.get()

        if not doc.exists:
            return {"error": "not_found"}

        data = doc.to_dict() or {}
        if data.get("userId") != user_id:
            return {"error": "not_found"}

        if data.get("feedback"):
            return {"error": "already_submitted"}

        feedback = {
            "outcome": outcome,
            "rating": rating,
            "comment": comment,
            "submittedAt": firestore.SERVER_TIMESTAMP,
        }
        ref.update({"feedback": feedback})

        logger.info(
            "flow_result_feedback_saved",
            result_id=result_id,
            user_id=user_id,
            outcome=outcome,
            rating=rating,
        )
        return {"feedback": {**feedback, "submittedAt": None}}

    def _to_response(self, data: dict[str, Any]) -> dict[str, Any]:
        """Convert Firestore doc to API response, generating signed URL if needed."""
        item: dict[str, Any] = {
            "id": data.get("id"),
            "agentSlug": data.get("agentSlug"),
            "agentName": data.get("agentName"),
            "input": data.get("input"),
            "resultKind": data.get("resultKind"),
            "resultData": data.get("resultData"),
            "rendererKey": data.get("rendererKey"),
            "durationMs": data.get("durationMs"),
            "createdAt": self._format_timestamp(data.get("createdAt")),
            "feedback": self._format_feedback(data.get("feedback")),
        }

        image_path = data.get("imageStoragePath")
        if image_path:
            item["imageUrl"] = self._generate_signed_url(image_path)
        else:
            item["imageUrl"] = None

        return item

    def _upload_image(
        self,
        *,
        user_id: str,
        result_id: str,
        image_base64: str,
    ) -> str | None:
        """Upload base64 image to Firebase Storage. Returns storage path or None."""
        try:
            image_bytes = base64.b64decode(image_base64)
            storage_path = f"flow-results/{user_id}/{result_id}.png"
            bucket = get_storage_bucket()
            blob = bucket.blob(storage_path)
            blob.upload_from_string(image_bytes, content_type="image/png")
            return storage_path
        except Exception as exc:
            logger.warning(
                "flow_result_image_upload_failed",
                result_id=result_id,
                user_id=user_id,
                error=str(exc),
            )
            return None

    def _generate_signed_url(self, storage_path: str) -> str | None:
        """Generate a temporary signed URL for the image."""
        try:
            bucket = get_storage_bucket()
            blob = bucket.blob(storage_path)
            expires_at = datetime.now(UTC) + timedelta(
                minutes=_SIGNED_URL_EXPIRATION_MINUTES,
            )
            url = blob.generate_signed_url(
                version="v4",
                expiration=expires_at,
                method="GET",
            )
            return str(url)
        except Exception as exc:
            logger.warning(
                "flow_result_signed_url_failed",
                storage_path=storage_path,
                error=str(exc),
            )
            return None

    @staticmethod
    def _format_timestamp(ts: Any) -> str | None:
        if ts is None:
            return None
        if hasattr(ts, "isoformat"):
            return ts.isoformat()
        return str(ts)

    @staticmethod
    def _format_feedback(feedback: Any) -> dict[str, Any] | None:
        if not feedback or not isinstance(feedback, dict):
            return None
        return {
            "outcome": feedback.get("outcome"),
            "rating": feedback.get("rating"),
            "comment": feedback.get("comment", ""),
            "submittedAt": (
                feedback["submittedAt"].isoformat()
                if hasattr(feedback.get("submittedAt"), "isoformat")
                else None
            ),
        }
