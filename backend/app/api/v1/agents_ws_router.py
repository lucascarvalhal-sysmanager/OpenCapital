from __future__ import annotations

import json
from uuid import uuid4

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.websockets import WebSocketState

from app.core.exceptions import AppException
from app.core.security import extract_bearer_token, verify_access_token
from app.services.agent_service import AgentService

router = APIRouter(prefix="/api/v1/agents", tags=["agent-stream"])
logger = structlog.get_logger("agent_ws")


def get_agent_service() -> AgentService:
    return AgentService()


def _sanitize_agent_result(result: object) -> dict:
    if not isinstance(result, dict):
        return {"events": []}

    # Canonical envelope format: {kind, data, renderer_key}
    if "kind" in result:
        sanitized: dict = {"kind": result["kind"]}
        if "data" in result:
            sanitized["data"] = result["data"]
        if result.get("renderer_key"):
            sanitized["renderer_key"] = result["renderer_key"]
        return sanitized

    # Legacy ADK events format: {events: [...]}
    events = result.get("events")
    if not isinstance(events, list):
        return {"events": []}

    sanitized_events: list[dict] = []
    for event in events:
        if not isinstance(event, dict):
            continue

        sanitized_event: dict = {}
        if "id" in event:
            sanitized_event["id"] = event.get("id")
        if "author" in event:
            sanitized_event["author"] = event.get("author")
        if "timestamp" in event:
            sanitized_event["timestamp"] = event.get("timestamp")
        if "code" in event:
            sanitized_event["code"] = event.get("code")
        if "message" in event:
            sanitized_event["message"] = event.get("message")

        content = event.get("content")
        if isinstance(content, dict):
            parts = content.get("parts")
            if isinstance(parts, list):
                visible_parts: list[dict] = []
                for part in parts:
                    if not isinstance(part, dict):
                        continue
                    if part.get("thought") is True:
                        continue
                    text = part.get("text")
                    if isinstance(text, str) and text.strip():
                        visible_parts.append({"text": text})
                    inline_data = part.get("inline_data")
                    if isinstance(inline_data, dict) and inline_data.get("data"):
                        visible_parts.append({"inline_data": inline_data})
                if visible_parts:
                    sanitized_event["content"] = {"role": content.get("role"), "parts": visible_parts}

        if sanitized_event:
            sanitized_events.append(sanitized_event)

    return {"events": sanitized_events}


def _resolve_ws_token(websocket: WebSocket) -> str:
    authorization = websocket.headers.get("authorization")
    if authorization:
        return extract_bearer_token(authorization)

    token = (websocket.query_params.get("token") or "").strip()
    if token:
        return token

    raise AppException(code="UNAUTHORIZED", detail="Missing token in websocket handshake", status_code=401)


@router.websocket("/{agent_id}/stream")
async def stream_agent(websocket: WebSocket, agent_id: str) -> None:
    connection_id = str(uuid4())
    request_id = connection_id

    try:
        token = _resolve_ws_token(websocket)
        user = verify_access_token(token)
        if user.role != "trader":
            raise AppException(code="FORBIDDEN", detail="Role is not allowed", status_code=403)
    except AppException as exc:
        await websocket.close(code=1008, reason=exc.code)
        logger.warning(
            "agent_ws_auth_failed",
            connection_id=connection_id,
            agent_id=agent_id,
            code=exc.code,
            status_code=exc.status_code,
        )
        return

    await websocket.accept()
    agent_service: AgentService | None = None
    logger.info("agent_ws_connected", connection_id=connection_id, agent_id=agent_id, user_id=user.uid)

    try:
        while True:
            raw_message = await websocket.receive_text()
            try:
                message = json.loads(raw_message)
            except json.JSONDecodeError:
                await websocket.send_json(
                    {
                        "type": "agent_error",
                        "payload": {
                            "agent_id": agent_id,
                            "code": "INVALID_MESSAGE_FORMAT",
                            "detail": "Mensagem invalida: esperado JSON",
                            "status_code": 400,
                        },
                    }
                )
                continue

            message_type = str(message.get("type") or "")
            payload = message.get("payload") if isinstance(message.get("payload"), dict) else {}

            if message_type == "ping":
                await websocket.send_json(
                    {
                        "type": "agent_thinking",
                        "payload": {"agent_id": agent_id, "status": "alive"},
                    }
                )
                continue

            if message_type != "agent_request":
                await websocket.send_json(
                    {
                        "type": "agent_error",
                        "payload": {
                            "agent_id": agent_id,
                            "code": "UNSUPPORTED_MESSAGE_TYPE",
                            "detail": "Tipo de mensagem nao suportado",
                            "status_code": 422,
                        },
                    }
                )
                continue

            user_input = str(payload.get("input") or "").strip()
            session_id = payload.get("session_id")
            image_base64 = payload.get("image_base64") if isinstance(payload.get("image_base64"), str) else None

            await websocket.send_json(
                {
                    "type": "agent_thinking",
                    "payload": {
                        "agent_id": agent_id,
                        "status": "processing",
                    },
                }
            )

            try:
                if agent_service is None:
                    agent_service = get_agent_service()
                result = await agent_service.invoke_agent(
                    agent_id=agent_id,
                    user_input=user_input,
                    session_id=session_id,
                    request_id=request_id,
                    caller_uid=user.uid,
                    image_base64=image_base64,
                )
                await websocket.send_json(
                    {
                        "type": "agent_response",
                        "payload": {
                            "agent_id": agent_id,
                            "duration_ms": result.get("duration_ms"),
                            "session_id": result.get("session_id"),
                            "recommendation_id": result.get("recommendation_id"),
                            "result": _sanitize_agent_result(result.get("result")),
                        },
                    }
                )
            except AppException as exc:
                await websocket.send_json(
                    {
                        "type": "agent_error",
                        "payload": {
                            "agent_id": agent_id,
                            "code": exc.code,
                            "detail": exc.detail,
                            "status_code": exc.status_code,
                        },
                    }
                )
    except WebSocketDisconnect:
        logger.info("agent_ws_disconnected", connection_id=connection_id, agent_id=agent_id, user_id=user.uid)
    except Exception:
        logger.exception("agent_ws_unhandled_error", connection_id=connection_id, agent_id=agent_id, user_id=user.uid)
        if websocket.client_state == WebSocketState.CONNECTED:
            await websocket.close(code=1011, reason="INTERNAL_SERVER_ERROR")
