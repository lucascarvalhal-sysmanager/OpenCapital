import os
import json
import re
from typing import Any, Literal
from google.adk.models.llm_response import LlmResponse
from google.adk.agents.context import Context
from pydantic import BaseModel, Field
from google.genai import types

class TradeAnalysisContract(BaseModel):
    decision: Literal["compra", "venda", "ficar_de_fora"]
    probability: int = Field(ge=0, le=100)
    thesis: str = Field(min_length=1, max_length=4000)


def _get_response_attr(llm_response: LlmResponse, snake_name: str, camel_name: str) -> Any:
    value = getattr(llm_response, snake_name, None)
    if value is not None:
        return value
    return getattr(llm_response, camel_name, None)


def _extract_text_response(llm_response: LlmResponse) -> str | None:
    content = getattr(llm_response, "content", None)
    parts = getattr(content, "parts", None)
    if not isinstance(parts, list):
        return None

    texts: list[str] = []
    for part in parts:
        if getattr(part, "function_call", None) is not None:
            return None
        text = getattr(part, "text", None)
        if isinstance(text, str) and text.strip():
            texts.append(text.strip())

    if not texts:
        return None
    return "\n".join(texts)


def _extract_json_payload(text: str) -> dict[str, Any] | None:
    try:
        payload = json.loads(text)
        return payload if isinstance(payload, dict) else None
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        return None

    try:
        payload = json.loads(match.group(0))
        return payload if isinstance(payload, dict) else None
    except json.JSONDecodeError:
        return None


def _normalize_decision(value: Any) -> str:
    normalized = str(value or "").strip().lower()
    mapping = {
        "buy": "compra",
        "compra": "compra",
        "comprar": "compra",
        "call": "compra",
        "sell": "venda",
        "venda": "venda",
        "vender": "venda",
        "put": "venda",
        "stay_out": "ficar_de_fora",
        "stay out": "ficar_de_fora",
        "ficar_de_fora": "ficar_de_fora",
        "ficar de fora": "ficar_de_fora",
        "no_trade": "ficar_de_fora",
        "no trade": "ficar_de_fora",
    }
    return mapping.get(normalized, "ficar_de_fora")


def _normalize_probability(value: Any) -> int:
    if isinstance(value, (int, float)):
        return max(0, min(100, int(round(float(value)))))

    text = str(value or "").strip().replace(",", ".")
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if not match:
        return 50
    return max(0, min(100, int(round(float(match.group(1))))))


def _extract_labeled_value(text: str, labels: list[str]) -> str | None:
    for label in labels:
        pattern = rf"{label}\s*[:\-]\s*(.+)"
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def _normalize_thesis(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return "Leitura conclusiva do gráfico sem tese explícita."

    text = re.sub(r"```[\s\S]*?```", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"^(thesis|por que|porque|why)\s*[:\-]\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(
        r"\bget_current_indicators\b",
        "os indicadores",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\bget_key_levels\b",
        "os níveis de preço",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\bget_pattern_winrate\b",
        "o contexto estatístico",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\bscore_visual_trade_setup\b",
        "a leitura visual",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\b(tool|tools|ferramenta|ferramentas|bigquery|fallback visual|endpoint|json)\b",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\b(reasoning|chain-of-thought|chain of thought|thought process|passo a passo interno|racioc[ií]nio interno)\b[:\-]?",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\s+", " ", text).strip()
    return text or "Leitura conclusiva do gráfico sem tese explícita."


def _coerce_trade_contract(text: str) -> TradeAnalysisContract:
    payload = _extract_json_payload(text) or {}

    decision = _normalize_decision(
        payload.get("decision")
        or payload.get("decisao")
        or payload.get("decisão")
        or _extract_labeled_value(text, ["decision", "decisao", "decisão"])
    )
    probability = _normalize_probability(
        payload.get("probability")
        or payload.get("probabilidade")
        or _extract_labeled_value(text, ["probability", "probabilidade"])
    )
    raw_thesis = (
        payload.get("thesis")
        or payload.get("por_que")
        or payload.get("porque")
        or payload.get("why")
        or _extract_labeled_value(text, ["thesis", "por que", "porque", "why"])
        or ""
    )

    return TradeAnalysisContract(
        decision=decision,
        probability=probability,
        thesis=_normalize_thesis(raw_thesis),
    )


def normalize_trade_contract_response(callback_context: Context, llm_response: LlmResponse) -> LlmResponse | None:
    if getattr(llm_response, "partial", False):
        return None

    text = _extract_text_response(llm_response)
    if not text:
        return None

    contract = _coerce_trade_contract(text)
    contract_payload = contract.model_dump()
    contract_json = json.dumps(contract_payload, ensure_ascii=False)

    callback_context.state["trade_response"] = contract_payload
    callback_context.state["trade_response_json"] = contract_json

    return LlmResponse(
        modelVersion=_get_response_attr(llm_response, "model_version", "modelVersion"),
        content=types.Content(
            role="model",
            parts=[types.Part(text=contract_json)],
        ),
        groundingMetadata=_get_response_attr(llm_response, "grounding_metadata", "groundingMetadata"),
        partial=_get_response_attr(llm_response, "partial", "partial"),
        turnComplete=_get_response_attr(llm_response, "turn_complete", "turnComplete"),
        finishReason=_get_response_attr(llm_response, "finish_reason", "finishReason"),
        errorCode=_get_response_attr(llm_response, "error_code", "errorCode"),
        errorMessage=_get_response_attr(llm_response, "error_message", "errorMessage"),
        interrupted=getattr(llm_response, "interrupted", None),
        customMetadata=_get_response_attr(llm_response, "custom_metadata", "customMetadata"),
        usageMetadata=_get_response_attr(llm_response, "usage_metadata", "usageMetadata"),
        avgLogprobs=_get_response_attr(llm_response, "avg_logprobs", "avgLogprobs"),
        logprobsResult=_get_response_attr(llm_response, "logprobs_result", "logprobsResult"),
        citationMetadata=_get_response_attr(llm_response, "citation_metadata", "citationMetadata"),
        interactionId=_get_response_attr(llm_response, "interaction_id", "interactionId"),
    )
