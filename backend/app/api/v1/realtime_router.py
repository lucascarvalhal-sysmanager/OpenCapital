import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.security import decode_access_token

router = APIRouter()


def _extract_bearer_token(websocket: WebSocket) -> str | None:
    auth_header = websocket.headers.get("authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return websocket.cookies.get("ws_access_token")


@router.websocket("/ws/agents")
async def trader_agents_stream(websocket: WebSocket):
    token = _extract_bearer_token(websocket)
    if not token:
        await websocket.close(code=1008, reason="Missing token")
        return

    try:
        payload = decode_access_token(token)
    except ValueError:
        await websocket.close(code=1008, reason="Invalid token")
        return

    if payload.get("role") != "trader":
        await websocket.close(code=1008, reason="Forbidden role")
        return

    user_id_raw = payload.get("sub")
    try:
        user_id = int(user_id_raw)
    except (TypeError, ValueError):
        await websocket.close(code=1008, reason="Invalid subject")
        return

    await websocket.accept()
    counter = 0

    try:
        while True:
            counter += 1
            now = datetime.now(timezone.utc).isoformat()
            await websocket.send_json(
                {
                    "type": "agent_update",
                    "timestamp": now,
                    "data": {
                        "userId": user_id,
                        "status": "connected",
                        "recommendation": f"Atualizacao em tempo real #{counter}",
                        "result": "pending",
                    },
                }
            )
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        return
