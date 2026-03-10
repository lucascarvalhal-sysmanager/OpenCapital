from __future__ import annotations

from typing import Any

import structlog
from firebase_admin import firestore

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

logger = structlog.get_logger("audit_service")

_MAX_PAYLOAD_LENGTH = 500


def _truncate_str(value: str, max_length: int = _MAX_PAYLOAD_LENGTH) -> str:
    if len(value) <= max_length:
        return value
    return value[:max_length] + "...[truncado]"


def _sanitize_and_truncate(value: Any) -> Any:
    """Sanitize and truncate payload for audit logging."""
    if value is None or isinstance(value, (int, float, bool)):
        return value
    if isinstance(value, str):
        return _truncate_str(value)
    if isinstance(value, dict):
        return {str(k): _sanitize_and_truncate(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_sanitize_and_truncate(item) for item in value]
    return _truncate_str(str(value))


class AuditService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    def log_flow_execution(
        self,
        *,
        agent_slug: str,
        user_id: str,
        input_data: Any,
        output_data: Any,
        status: str,
        request_id: str | None = None,
        duration_ms: int | None = None,
        error_detail: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> str:
        """Log a flow execution to audit_logs (append-only)."""
        audit_ref = self.db.collection("audit_logs").document()
        doc: dict[str, Any] = {
            "id": audit_ref.id,
            "agentSlug": str(agent_slug or "").strip(),
            "userId": str(user_id or "").strip(),
            "action": "flow.execute",
            "inputData": _sanitize_and_truncate(input_data),
            "outputData": _sanitize_and_truncate(output_data),
            "status": status,
            "requestId": request_id,
            "durationMs": duration_ms,
            "errorDetail": _truncate_str(str(error_detail)) if error_detail else None,
            "timestamp": firestore.SERVER_TIMESTAMP,
        }
        if extra:
            if extra.get("model"):
                doc["model"] = extra["model"]
            if extra.get("tokens"):
                doc["tokens"] = extra["tokens"]
        audit_ref.set(doc)

        logger.info(
            "flow_execution_logged",
            audit_id=audit_ref.id,
            agent_slug=agent_slug,
            user_id=user_id,
            status=status,
            request_id=request_id,
        )
        return audit_ref.id

    @staticmethod
    def _to_json_safe(value: Any) -> Any:
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, dict):
            return {str(key): AuditService._to_json_safe(inner) for key, inner in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [AuditService._to_json_safe(item) for item in value]
        if hasattr(value, "model_dump") and callable(value.model_dump):
            try:
                return AuditService._to_json_safe(value.model_dump())
            except Exception:
                return str(value)
        if hasattr(value, "__dict__"):
            try:
                return AuditService._to_json_safe(vars(value))
            except Exception:
                return str(value)
        return str(value)

    def record_recommendation(
        self,
        *,
        user_id: str,
        agent_id: str,
        action: str,
        input_data: Any,
        decision: Any,
        justification: str,
        result: Any,
        request_id: str | None = None,
    ) -> str:
        recommendation_ref = self.db.collection("recommendations").document()
        recommendation_payload = {
            "id": recommendation_ref.id,
            "userId": user_id,
            "agentId": agent_id,
            "action": action,
            "inputData": self._to_json_safe(input_data),
            "decision": self._to_json_safe(decision),
            "justification": str(justification or "").strip(),
            "result": self._to_json_safe(result),
            "requestId": request_id,
            "createdAt": firestore.SERVER_TIMESTAMP,
        }
        recommendation_ref.set(recommendation_payload)

        audit_ref = self.db.collection("audit_logs").document()
        audit_ref.set(
            {
                "id": audit_ref.id,
                "recommendationId": recommendation_ref.id,
                "userId": user_id,
                "agentId": agent_id,
                "action": action,
                "inputData": recommendation_payload["inputData"],
                "decision": recommendation_payload["decision"],
                "justification": recommendation_payload["justification"],
                "result": recommendation_payload["result"],
                "requestId": request_id,
                "timestamp": firestore.SERVER_TIMESTAMP,
            }
        )
        return recommendation_ref.id

    def submit_feedback(
        self,
        *,
        recommendation_id: str,
        agent_id: str,
        user_id: str,
        rating: int,
        comment: str | None,
        request_id: str | None = None,
    ) -> dict[str, Any]:
        normalized_recommendation_id = str(recommendation_id or "").strip()
        if not normalized_recommendation_id:
            raise AppException(
                code="RECOMMENDATION_FEEDBACK_INVALID",
                detail="recommendation_id e obrigatorio",
                status_code=422,
                field="recommendation_id",
            )

        doc_ref = self.db.collection("recommendations").document(normalized_recommendation_id)
        snapshot = doc_ref.get()
        if not getattr(snapshot, "exists", False):
            raise AppException(
                code="RECOMMENDATION_NOT_FOUND",
                detail="Recomendacao nao encontrada",
                status_code=404,
            )

        recommendation = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
        if not isinstance(recommendation, dict):
            recommendation = {}

        recommendation_user_id = str(recommendation.get("userId") or "").strip()
        recommendation_agent_id = str(recommendation.get("agentId") or "").strip()
        if recommendation_user_id != user_id:
            raise AppException(
                code="RECOMMENDATION_FEEDBACK_FORBIDDEN",
                detail="Voce nao pode enviar feedback para esta recomendacao",
                status_code=403,
            )
        if recommendation_agent_id and recommendation_agent_id != agent_id:
            raise AppException(
                code="RECOMMENDATION_NOT_FOUND",
                detail="Recomendacao nao encontrada para este agente",
                status_code=404,
            )

        feedback = {
            "rating": rating,
            "comment": str(comment or "").strip(),
            "user_id": user_id,
            "submitted_at": firestore.SERVER_TIMESTAMP,
        }
        doc_ref.update({"feedback": feedback, "feedbackRequestId": request_id})

        logger.info(
            "recommendation_feedback_saved",
            recommendation_id=normalized_recommendation_id,
            agent_id=agent_id,
            user_id=user_id,
            request_id=request_id,
        )

        return {
            "recommendation_id": normalized_recommendation_id,
            "agent_id": agent_id,
            "feedback": {"rating": feedback["rating"], "comment": feedback["comment"]},
            "status": "saved",
        }
