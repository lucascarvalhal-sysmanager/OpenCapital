import base64
import json
import os
import uuid
from pathlib import Path
from urllib import error, request

import pytest
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

BASE_URL = os.getenv(
    "ADK_API_BASE_URL",
    "https://print-and-trade-dev-1045153646506.us-central1.run.app",
).rstrip("/")
APP_NAME = os.getenv("ADK_APP_NAME", "print_and_trade")
USER_ID = os.getenv("ADK_TEST_USER_ID", "test-user")
ID_TOKEN = os.getenv("CLOUD_RUN_ID_TOKEN", "")
DEFAULT_IMAGE_PATH = Path(__file__).resolve().parents[3] / "docs" / "trades" / "foto-pc-6.jpeg"


def _is_auth_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "credentials" in msg or "permission denied" in msg or "unauthenticated" in msg or "forbidden" in msg


def _response_to_text(response) -> str:
    if response is None:
        return ""
    if isinstance(response, str):
        return response
    try:
        return json.dumps(response, ensure_ascii=False)
    except Exception:
        return str(response)


def _load_test_image() -> tuple[str, str]:
    image_path = Path(os.getenv("TEST_IMAGE_PATH", str(DEFAULT_IMAGE_PATH))).expanduser().resolve()
    assert image_path.exists(), f"Imagem de teste não encontrada: {image_path}"

    suffix = image_path.suffix.lower()
    mime = "image/png" if suffix == ".png" else "image/jpeg"

    with open(image_path, "rb") as f:
        image_b64 = base64.b64encode(f.read()).decode("utf-8")
    return image_b64, mime


def _http_json(method: str, url: str, payload: dict | None = None):
    headers = {"Content-Type": "application/json"}
    if ID_TOKEN:
        headers["Authorization"] = f"Bearer {ID_TOKEN}"

    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    req = request.Request(url=url, data=data, headers=headers, method=method)
    try:
        with request.urlopen(req, timeout=90) as resp:
            body = resp.read().decode("utf-8")
            if not body:
                return None
            return json.loads(body)
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"HTTP {exc.code} em {url}: {body}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"Falha de rede em {url}: {exc}") from exc


def test_print_and_trade_cloud_run_with_image():
    if BASE_URL.endswith("/docs"):
        pytest.fail(
            "ADK_API_BASE_URL deve apontar para a raiz do serviço, não para /docs. "
            f"Valor atual: {BASE_URL}"
        )

    session_id = f"s-{uuid.uuid4().hex[:12]}"
    session_url = f"{BASE_URL}/apps/{APP_NAME}/users/{USER_ID}/sessions/{session_id}"

    try:
        session_output = _http_json("POST", session_url, {"userName": USER_ID})
    except Exception as exc:
        if _is_auth_error(exc):
            pytest.skip(f"Sem credencial/permissão para executar teste no Cloud Run: {exc}")
        pytest.fail(f"Falha ao criar sessão no ADK API Server: {exc}")

    created_session_id = session_output.get("id") if isinstance(session_output, dict) else None
    if created_session_id != session_id:
        pytest.fail(f"Sessão retornada inesperada. Esperado={session_id} Recebido={created_session_id}")
    print(f"\n[SESSION_ID] {session_id}")

    image_b64, mime_type = _load_test_image()

    query_payload = {
        "appName": APP_NAME,
        "userId": USER_ID,
        "sessionId": session_id,
        "newMessage": {
            "role": "user",
            "parts": [
                {"text": "Com base nessa imagem, devo comprar (call) ou vender (put)?"},
                {
                    "inlineData": {
                        "mimeType": mime_type,
                        "data": image_b64,
                    }
                },
            ]
        },
    }
    run_url = f"{BASE_URL}/run"

    try:
        response = _http_json("POST", run_url, query_payload)
    except Exception as exc:
        if _is_auth_error(exc):
            pytest.skip(f"Sem credencial/permissão para executar teste no Cloud Run: {exc}")
        pytest.fail(f"Falha ao consultar /run no ADK API Server: {exc}")

    response_text = _response_to_text(response)
    print("\n[AGENT_RESPONSE]")
    if isinstance(response, (dict, list)):
        print(json.dumps(response, ensure_ascii=False, indent=2))
    else:
        print(response_text)
    assert response_text.strip() != ""
