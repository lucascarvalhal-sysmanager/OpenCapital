import json
import os
import uuid
from pathlib import Path
from urllib import error, request

import pytest
from dotenv import load_dotenv

# Carrega explicitamente o .env deste agente para evitar depender do cwd.
load_dotenv(Path(__file__).parent / ".env")

BASE_URL = os.getenv(
    "ADK_API_BASE_URL",
    "https://agent-klarifeed-analyst-1045153646506.us-central1.run.app",
).rstrip("/")
APP_NAME = os.getenv("ADK_APP_NAME", "klarifeed_analyst")
USER_ID = os.getenv("ADK_TEST_USER_ID", "test-user")
ID_TOKEN = os.getenv("CLOUD_RUN_ID_TOKEN", "")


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


def _http_json(method: str, url: str, payload: dict | None = None):
    headers = {"Content-Type": "application/json"}
    if ID_TOKEN:
        headers["Authorization"] = f"Bearer {ID_TOKEN}"

    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    req = request.Request(url=url, data=data, headers=headers, method=method)
    try:
        with request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode("utf-8")
            if not body:
                return None
            return json.loads(body)
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"HTTP {exc.code} em {url}: {body}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"Falha de rede em {url}: {exc}") from exc


def test_klarifeed_analyst_cloud_run_discuss_news_with_state():
    if BASE_URL.endswith("/docs"):
        pytest.fail(
            "ADK_API_BASE_URL deve apontar para a raiz do serviço, não para /docs. "
            f"Valor atual: {BASE_URL}"
        )

    # Estado baseado nas variáveis que o agente espera
    user_state = {
        "news": "# Título do Artigo\nO banco central decidiu aumentar a taxa de juros em 0,5% na última reunião...\n## Referências\n- [Exame](https://exame.com): Banco Central aumenta taxa Selic",
        "userName": "Alice",
        "experienceYears": 2,
        "riskToleranceLevel": 2,
        "investmentProfile": "conservador",
        "investmentMode": "médio prazo",
        "marketKnowledge": "básico",
    }
    session_id = f"s-{uuid.uuid4().hex[:12]}"
    session_url = f"{BASE_URL}/apps/{APP_NAME}/users/{USER_ID}/sessions/{session_id}"

    try:
        session_output = _http_json("POST", session_url, user_state)
    except Exception as exc:
        if _is_auth_error(exc):
            pytest.skip(f"Sem credencial/permissão para executar teste no Cloud Run: {exc}")
        pytest.fail(f"Falha ao criar sessão no ADK API Server: {exc}")

    created_session_id = session_output.get("id") if isinstance(session_output, dict) else None
    if created_session_id != session_id:
        pytest.fail(f"Sessão retornada inesperada. Esperado={session_id} Recebido={created_session_id}")
    print(f"\n[SESSION_ID] {session_id}")

    query_payload = {
        "appName": APP_NAME,
        "userId": USER_ID,
        "sessionId": session_id,
        "newMessage": {
            "role": "user",
            "parts": [
                {"text": "Como essa notícia impacta meus investimentos em renda fixa?"},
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