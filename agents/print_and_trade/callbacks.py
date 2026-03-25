import json
import re
import unicodedata
from typing import Any, Literal
from google.adk.models.llm_response import LlmResponse
from google.adk.agents.context import Context
from pydantic import BaseModel, Field, field_validator
from google.genai import types

PATTERN_TRANSLATIONS_PTBR = {
    "hammer": "martelo",
    "inverted_hammer": "martelo invertido",
    "shooting_star": "estrela cadente",
    "engulfing_bullish": "engolfo de alta",
    "engulfing_bearish": "engolfo de baixa",
    "harami_bullish": "harami de alta",
    "harami_bearish": "harami de baixa",
    "piercing_line": "linha de perfuração",
    "dark_cloud_cover": "nuvem escura",
    "morning_star": "estrela da manhã",
    "evening_star": "estrela da tarde",
    "doji_dragonfly": "doji libélula",
    "doji_gravestone": "doji lápide",
}

PATTERN_ALIASES = {
    "hammer": {"hammer", "martelo"},
    "inverted_hammer": {"inverted_hammer", "inverted hammer", "martelo_invertido", "martelo invertido"},
    "shooting_star": {"shooting_star", "shooting star", "estrela_cadente", "estrela cadente"},
    "engulfing_bullish": {"engulfing_bullish", "bullish_engulfing", "engolfo_de_alta", "engolfo de alta"},
    "engulfing_bearish": {"engulfing_bearish", "bearish_engulfing", "engolfo_de_baixa", "engolfo de baixa"},
    "harami_bullish": {"harami_bullish", "bullish_harami", "harami_de_alta", "harami de alta"},
    "harami_bearish": {"harami_bearish", "bearish_harami", "harami_de_baixa", "harami de baixa"},
    "piercing_line": {"piercing_line", "piercing line", "linha_de_perfuracao", "linha de perfuracao", "linha de perfuração"},
    "dark_cloud_cover": {"dark_cloud_cover", "dark cloud cover", "nuvem_escura", "nuvem escura"},
    "morning_star": {"morning_star", "morning star", "estrela_da_manha", "estrela da manha", "estrela da manhã"},
    "evening_star": {"evening_star", "evening star", "estrela_da_tarde", "estrela da tarde"},
    "doji_dragonfly": {"doji_dragonfly", "dragonfly_doji", "doji_libelula", "doji libelula", "doji libélula"},
    "doji_gravestone": {"doji_gravestone", "gravestone_doji", "doji_lapide", "doji lapide", "doji lápide"},
}

class Target(BaseModel):
    label: str = ""
    price: float = 0.0
    probability: int = Field(default=50, ge=0, le=100)
    risk_reward: str = ""

class TradeSetup(BaseModel):
    entry: float | None = None
    stop_loss: float | None = None
    targets: list[Target] = Field(default_factory=list)

class Signal(BaseModel):
    decision: Literal["COMPRA", "VENDA", "FICAR_DE_FORA", "FOTO_INVALIDA"] = "COMPRA"
    confidence: int = Field(default=50, ge=0, le=100)
    technical_score: int = Field(default=50, ge=0, le=100)
    confluence: str = ""
    
    @field_validator('decision', mode='before')
    def parse_decision(cls, v):
        if not v:
            return "COMPRA"
        v = str(v).strip().upper().replace(" ", "_").replace("Á", "A").replace("Í", "I")
        return v if v in ["COMPRA", "VENDA", "FICAR_DE_FORA", "FOTO_INVALIDA"] else "COMPRA"

def _normalize_symbol(value: Any) -> str:
    text = str(value or "").strip().upper()
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[^A-Z0-9.$\_-]", "", text)
    return text[:32]

class Market(BaseModel):
    symbol: str = ""
    timeframe: str = ""
    trend: str = ""
    
    @field_validator('symbol', mode='before')
    def parse_symbol(cls, v):
        return _normalize_symbol(v)

class Analysis(BaseModel):
    patterns: list[str] = Field(default_factory=list)
    context: str = "Leitura conclusiva do gráfico."
    main_reason: str = "Motivo não extraído."

class Levels(BaseModel):
    support: list[float] = Field(default_factory=list)
    resistance: list[float] = Field(default_factory=list)

class Risk(BaseModel):
    invalidation: str = ""
    warnings: list[str] = Field(default_factory=list)

class FullTradeAnalysisContract(BaseModel):
    signal: Signal = Field(default_factory=Signal)
    market: Market = Field(default_factory=Market)
    analysis: Analysis = Field(default_factory=Analysis)
    levels: Levels = Field(default_factory=Levels)
    trade_setup: TradeSetup = Field(default_factory=TradeSetup)
    risk: Risk = Field(default_factory=Risk)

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

def _strip_accents(text: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFKD", text) if not unicodedata.combining(char)
    )

def _normalize_pattern_token(value: Any) -> str:
    text = _strip_accents(str(value or "").strip().lower())
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")

def _translate_pattern_to_ptbr(pattern_name: Any) -> str | None:
    normalized = _normalize_pattern_token(pattern_name)
    if not normalized:
        return None

    for canonical_name, aliases in PATTERN_ALIASES.items():
        normalized_aliases = {_normalize_pattern_token(alias) for alias in aliases}
        if normalized == canonical_name or normalized in normalized_aliases:
            return PATTERN_TRANSLATIONS_PTBR.get(canonical_name)
    return None

def _extract_patterns_from_text(text: str) -> list[str]:
    matches: list[str] = []
    normalized_text = _normalize_pattern_token(text)
    if not normalized_text:
        return matches

    token_stream = f"_{normalized_text}_"
    for canonical_name, translated_name in PATTERN_TRANSLATIONS_PTBR.items():
        aliases = PATTERN_ALIASES.get(canonical_name, set())
        candidates = {canonical_name, *aliases}
        normalized_candidates = {_normalize_pattern_token(candidate) for candidate in candidates}
        for candidate in normalized_candidates:
            if candidate and f"_{candidate}_" in token_stream:
                matches.append(translated_name)
                break

    deduped_matches: list[str] = []
    seen: set[str] = set()
    for match in matches:
        if match not in seen:
            seen.add(match)
            deduped_matches.append(match)
    return deduped_matches

def _normalize_identified_patterns(value: Any) -> list[str]:
    raw_values: list[Any]
    if value is None:
        raw_values = []
    elif isinstance(value, list):
        raw_values = value
    elif isinstance(value, tuple):
        raw_values = list(value)
    elif isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raw_values = []
        else:
            try:
                parsed = json.loads(stripped)
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, list):
                raw_values = parsed
            elif isinstance(parsed, str):
                raw_values = [parsed]
            else:
                raw_values = re.split(r"\s*[,\n;/|]\s*", stripped)
    else:
        raw_values = [value]

    translated_patterns: list[str] = []
    for item in raw_values:
        translated = _translate_pattern_to_ptbr(item)
        if translated:
            translated_patterns.append(translated)
            continue
        if isinstance(item, str):
            extracted = _extract_patterns_from_text(item)
            if extracted:
                translated_patterns.extend(extracted)
            else:
                cleaned = item.strip()
                if cleaned and len(cleaned) <= 60:
                    cleaned_lower = cleaned.lower()
                    ignore_list = ["nenhum", "none", "n/a", "null", "nenhum padrão", "nenhum padrao", "nenhum identificado"]
                    if not any(ignore in cleaned_lower for ignore in ignore_list) and len(cleaned.split()) <= 4:
                        translated_patterns.append(cleaned)

    deduped_patterns: list[str] = []
    seen: set[str] = set()
    for pattern in translated_patterns:
        if pattern not in seen:
            seen.add(pattern)
            deduped_patterns.append(pattern)
    return deduped_patterns

def _coerce_trade_contract(text: str) -> FullTradeAnalysisContract:
    payload = _extract_json_payload(text) or {}
    
    # Process translated patterns if they exist in the payload
    analysis = payload.get("analysis") or {}
    if isinstance(analysis, dict):
        patterns = analysis.get("patterns")
        if patterns:
            analysis["patterns"] = _normalize_identified_patterns(patterns)
        payload["analysis"] = analysis

    try:
        return FullTradeAnalysisContract(**payload)
    except Exception as e:
        # On error, we try to create an empty contract and fill in whatever is valid from the payload 
        # to salvage data instead of losing everything.
        fallback = FullTradeAnalysisContract()
        
        signal_data = payload.get("signal")
        if isinstance(signal_data, dict):
            decision_raw = str(signal_data.get("decision", "")).strip().upper().replace(" ", "_").replace("Á", "A").replace("Í", "I")
            if decision_raw in ["COMPRA", "VENDA", "FICAR_DE_FORA", "FOTO_INVALIDA"]:
                fallback.signal.decision = decision_raw # type: ignore
            conf = signal_data.get("confidence")
            if isinstance(conf, int): fallback.signal.confidence = conf
            tech_score = signal_data.get("technical_score")
            if isinstance(tech_score, int): fallback.signal.technical_score = tech_score
            fallback.signal.confluence = str(signal_data.get("confluence", ""))
            
        market_data = payload.get("market")
        if isinstance(market_data, dict):
            fallback.market.symbol = _normalize_symbol(market_data.get("symbol", ""))
            fallback.market.timeframe = str(market_data.get("timeframe", ""))
            fallback.market.trend = str(market_data.get("trend", ""))
            
        analysis_data = payload.get("analysis")
        if isinstance(analysis_data, dict):
            fallback.analysis.patterns = analysis_data.get("patterns", [])
            fallback.analysis.context = str(analysis_data.get("context", fallback.analysis.context))
            fallback.analysis.main_reason = str(analysis_data.get("main_reason", fallback.analysis.main_reason))
            
        levels_data = payload.get("levels")
        if isinstance(levels_data, dict):
            fallback.levels.support = levels_data.get("support", [])
            fallback.levels.resistance = levels_data.get("resistance", [])
            
        trade_setup_data = payload.get("trade_setup")
        if isinstance(trade_setup_data, dict):
            entry = trade_setup_data.get("entry")
            if isinstance(entry, (int, float)): fallback.trade_setup.entry = float(entry)
            sl = trade_setup_data.get("stop_loss")
            if isinstance(sl, (int, float)): fallback.trade_setup.stop_loss = float(sl)
            
        risk_data = payload.get("risk")
        if isinstance(risk_data, dict):
            fallback.risk.invalidation = str(risk_data.get("invalidation", ""))
            fallback.risk.warnings = risk_data.get("warnings", [])

        return fallback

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
