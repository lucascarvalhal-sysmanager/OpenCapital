import base64
import json
import os
from pathlib import Path

import pytest
import vertexai
from dotenv import load_dotenv
from google.cloud.aiplatform_v1 import types as aip_types
from vertexai import agent_engines
from vertexai.agent_engines import _utils as ae_utils

load_dotenv(Path(__file__).parent / ".env")

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "pc-open-capital-dev")
LOCATION = os.getenv("AGENT_ENGINE_LOCATION", "us-central1")
RESOURCE_NAME = "projects/1045153646506/locations/us-central1/reasoningEngines/5166850330012418048"
QUERY_URL = "https://us-central1-aiplatform.googleapis.com/v1/projects/pc-open-capital-dev/locations/us-central1/reasoningEngines/5166850330012418048:query"
DEFAULT_IMAGE_PATH = Path(__file__).resolve().parents[2] / "docs" / "trades" / "foto-pc-6.jpeg"


def _is_auth_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "credentials" in msg or "permission denied" in msg or "unauthenticated" in msg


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


def test_print_and_trade_remote_hello_with_state():
    vertexai.init(project=PROJECT_ID, location=LOCATION)
    remote_agent = agent_engines.get(RESOURCE_NAME)

    operation_names = {schema.get("name") for schema in remote_agent.operation_schemas()}

    create_session_method = "async_create_session" if "async_create_session" in operation_names else "create_session"
    if create_session_method not in operation_names:
        pytest.fail(f"O Agent Engine não expõe create_session. Métodos disponíveis: {sorted(operation_names)}")

    query_method_order = ["query", "async_query", "stream_query", "async_stream_query"]
    query_method = next((m for m in query_method_order if m in operation_names), None)
    if not query_method:
        pytest.fail(f"O Agent Engine não expõe método de query. Métodos disponíveis: {sorted(operation_names)}")

    def _call_query_reasoning_engine(class_method: str, payload: dict):
        response = remote_agent.execution_api_client.query_reasoning_engine(
            request=aip_types.QueryReasoningEngineRequest(
                name=remote_agent.resource_name,
                class_method=class_method,
                input=payload,
            )
        )
        output = ae_utils.to_dict(response)
        return output.get("output", output)

    def _call_stream_query_reasoning_engine(class_method: str, payload: dict):
        stream = remote_agent.execution_api_client.stream_query_reasoning_engine(
            request=aip_types.StreamQueryReasoningEngineRequest(
                name=remote_agent.resource_name,
                class_method=class_method,
                input=payload,
            )
        )
        chunks = []
        for chunk in stream:
            for parsed_json in ae_utils.yield_parsed_json(chunk):
                if parsed_json is not None:
                    chunks.append(parsed_json)
        return chunks

    try:
        session_output = _call_query_reasoning_engine(
            create_session_method,
            {"user_id": "test-user", "state": {"userName": "test-user"}},
        )
    except Exception as exc:
        if _is_auth_error(exc):
            pytest.skip(f"Sem credencial/permissão para executar teste remoto: {exc}")
        pytest.fail(f"Falha ao criar sessão remota: {exc}")

    session_id = session_output.get("id") if isinstance(session_output, dict) else None
    if not session_id:
        pytest.fail(f"Não foi possível obter session_id. Retorno de create_session: {session_output}")
    print(f"\n[SESSION_ID] {session_id}")
    image_b64, mime_type = _load_test_image()

    query_payload = {
        "user_id": "test-user",
        "session_id": session_id,
        "message": {
            "parts": [
                {"text": "Com base nessa imagem, devo comprar ou não?"},
                {
                    "inline_data": {
                        "mime_type": mime_type,
                        "data": image_b64,
                    }
                },
            ]
        },
    }

    try:
        if query_method in {"stream_query", "async_stream_query"}:
            response = _call_stream_query_reasoning_engine(query_method, query_payload)
        else:
            response = _call_query_reasoning_engine(query_method, query_payload)
    except Exception as exc:
        if _is_auth_error(exc):
            pytest.skip(f"Sem credencial/permissão para executar teste remoto: {exc}")
        pytest.fail(f"Falha ao consultar o Agent Engine remoto: {exc}")

    response_text = _response_to_text(response)
    print("\n[AGENT_RESPONSE]")
    if isinstance(response, (dict, list)):
        print(json.dumps(response, ensure_ascii=False, indent=2))
    else:
        print(response_text)
    assert response_text.strip() != ""
