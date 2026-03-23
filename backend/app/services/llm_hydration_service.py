"""LLM hydration service for enriching trade signals with Gemini 2.5 Flash.

Uses direct HTTP calls to Gemini API (more reliable than SDK).
Generates rich analysis text (main_reason, patterns, context) following
the OpenCapital Lâmina Técnica methodology.
"""
from __future__ import annotations

import json
from typing import Any

import httpx
import structlog

from app.core.config import Settings, get_settings

logger = structlog.get_logger("llm_hydration")

_GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

_SYSTEM_PROMPT = """\
Você é um analista técnico profissional certificado (CNPI-T), especialista em Day Trade na B3.

Sua função é analisar dados técnicos estruturados de um ativo e gerar uma análise concisa e \
acionável para o trader. Você deve aplicar as seguintes metodologias conforme relevante:

**Teoria de Dow**: Identifique a tendência primária e secundária. Classifique a fase de mercado \
(acumulação, markup, distribuição, markdown).

**Ondas de Elliott**: Quando possível, identifique em qual onda o ativo pode estar (impulsiva 1-5 \
ou corretiva A-B-C).

**Wyckoff**: Identifique eventos como Spring, UTAD, Sign of Strength, Sign of Weakness, \
e fases de acumulação/distribuição baseado no volume e price action.

**Fibonacci**: Mencione se o preço está próximo de retrações (38.2%, 50%, 61.8%) ou extensões \
relevantes.

**Al Brooks (Price Action)**: Classifique candles (Bull Bar, Bear Bar), identifique contexto \
(tendência vs range), Breakout Pullback, Failed Breakout, Barb Wire.

**Oliver Velez**: Identifique Candles de Poder, Micro Pullback, Gap de Poder, Climax Reversal.

**Larry Williams**: Identifique padrão 1-2-3, OOPS! setup, ciclos de mercado.

**John Bollinger**: Analise squeeze, caminhada nas bandas, toques fora das bandas.

**Indicadores**: Interprete RSI, MACD, ADX, ATR, Bollinger Bands, OBV no contexto da decisão.

**Regras**:
- Responda SEMPRE em português brasileiro
- Seja direto e conciso — o trader precisa de clareza, não de texto longo
- Nunca invente dados — use APENAS os indicadores fornecidos
- Se ADX < 20, mencione o protocolo de cautela (mercado lateral)
- Se RSI > 70 ou < 30, alerte sobre sobrecompra/sobrevenda
"""

_USER_PROMPT_TEMPLATE = """\
Analise os dados abaixo e gere a análise técnica:

**Ativo**: {symbol} | **Decisão**: {decision} | **Cenário**: {cenario}
**Preço**: {price} | **Trend**: {trend} | **Trend vs Decisão**: {trend_rel}

**Indicadores**:
- RSI(14): {rsi} | MACD Histograma: {macd_hist} | ADX: {adx}
- ATR(14): {atr} | Bollinger %B: {bb_pct} | BB Bandwidth: {bb_bw}
- SMA8: {sma_8} | SMA20: {sma_20} | SMA50: {sma_50} | SMA200: {sma_200}
- OBV Trend: {obv_trend} | Volume: {volume_status}

**Padrões de Candle detectados**: {patterns}
**Scores**: Bull {bull_score} vs Bear {bear_score} | Confluência indicadores: {indicator_conf}/4

**Setup**:
- Entrada: {entry} | Stop: {stop} | TP1: {tp1} | TP2: {tp2}
- Suporte: {support} | Resistência: {resistance}

Responda em JSON com exatamente esta estrutura:
{{
  "main_reason": "1-2 frases com a tese principal do trade, citando os indicadores e padrões mais relevantes",
  "patterns": ["lista", "de", "padrões", "identificados"],
  "context": "2-3 frases de contexto de mercado aplicando as metodologias relevantes (Dow, Wyckoff, etc)"
}}
"""


def _build_prompt(signal: dict[str, Any]) -> str:
    s = signal.get("signal", {})
    m = signal.get("market", {})
    a = signal.get("analysis", {})
    meta = signal.get("metadata", {})
    setup = signal.get("trade_setup", {})
    levels = signal.get("levels", {})
    targets = setup.get("targets", [])

    return _USER_PROMPT_TEMPLATE.format(
        symbol=m.get("symbol", "?"),
        decision=s.get("decision", "?"),
        cenario=a.get("cenario", "?"),
        price=setup.get("entry", "?"),
        trend=m.get("trend", "?"),
        trend_rel=a.get("trend_rel", "?"),
        rsi=meta.get("rsi_14", "?"),
        macd_hist=meta.get("macd_histogram", "?"),
        adx=meta.get("adx", "?"),
        atr=meta.get("atr_14", "?"),
        bb_pct=meta.get("bb_percent_b", "?"),
        bb_bw=meta.get("bb_bandwidth", "?"),
        sma_8=meta.get("sma_8", "?"),
        sma_20=meta.get("sma_20", "?"),
        sma_50=meta.get("sma_50", "?"),
        sma_200=meta.get("sma_200", "?"),
        obv_trend=meta.get("obv_trend", "?"),
        volume_status="acima da media" if "Volume abaixo" not in str(signal.get("risk", {}).get("warnings", [])) else "abaixo da media",
        patterns=", ".join(a.get("patterns", [])) or "Nenhum no candle atual",
        bull_score=meta.get("bull_score", 0),
        bear_score=meta.get("bear_score", 0),
        indicator_conf=meta.get("indicator_confluence", 0),
        entry=setup.get("entry", "?"),
        stop=setup.get("stop_loss", "?"),
        tp1=targets[0].get("price", "?") if targets else "?",
        tp2=targets[1].get("price", "?") if len(targets) > 1 else "?",
        support=levels.get("support", ["?"])[0],
        resistance=levels.get("resistance", ["?"])[0],
    )


class LLMHydrationService:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._http: httpx.Client | None = None

    @property
    def _client(self) -> httpx.Client:
        if self._http is None:
            self._http = httpx.Client(timeout=15.0)
        return self._http

    def hydrate(self, signal: dict[str, Any]) -> dict[str, Any] | None:
        """Generate rich analysis for a signal using Gemini API."""
        symbol = signal.get("market", {}).get("symbol", "?")
        api_key = self._settings.gemini_api_key
        if not api_key:
            logger.warning("llm_hydration_skip_no_key", symbol=symbol)
            return None

        try:
            prompt = _build_prompt(signal)
            url = _GEMINI_API_URL.format(model=self._settings.gemini_model)
            payload = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "systemInstruction": {"parts": [{"text": _SYSTEM_PROMPT}]},
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "temperature": 0.3,
                    "maxOutputTokens": 500,
                },
            }

            response = self._client.post(f"{url}?key={api_key}", json=payload)
            response.raise_for_status()

            data = response.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            parsed = json.loads(text)

            logger.info("llm_hydration_success", symbol=symbol)
            return {
                "main_reason": parsed.get("main_reason"),
                "patterns": parsed.get("patterns", []),
                "context": parsed.get("context"),
            }

        except Exception as e:
            logger.warning("llm_hydration_error", symbol=symbol, error=str(e))
            return None


_instance: LLMHydrationService | None = None


def get_llm_hydration_service() -> LLMHydrationService:
    global _instance
    if _instance is None:
        _instance = LLMHydrationService()
    return _instance
