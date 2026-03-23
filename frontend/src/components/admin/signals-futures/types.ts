export type FuturesSignal = {
  signal: {
    decision: "compra" | "venda";
    confidence: number;
    technical_score: number;
    confluence: string;
  };
  market: {
    symbol: string;
    timeframe: string;
    trend: string;
  };
  analysis: {
    patterns: string[];
    context: string;
    main_reason: string | null;
    cenario: string;
    trend_rel: string;
  };
  levels: {
    support: number[];
    resistance: number[];
  };
  trade_setup: {
    entry: number;
    stop_loss: number;
    tp_ratio: number;
    stop_ratio: number;
    targets: { label: string; price: number; risk_reward: string }[];
  };
  risk: {
    invalidation: string;
    warnings: string[];
  };
  metadata: {
    created_at: string;
    rsi_14: number;
    macd_histogram: number;
    adx: number;
    atr_14: number;
    bb_percent_b: number;
    sma_8: number;
    sma_20: number;
    sma_50: number;
    sma_200: number;
    obv_trend: string;
    indicator_confluence: number;
    bull_score: number;
    bear_score: number;
    volatility: number;
  };
  refreshed_at?: string;
};

export type FuturesSignalsResponse = {
  signals: Record<string, FuturesSignal>;
  last_refresh: string | null;
  count: number;
};

export type ValidationSummary = {
  total: number;
  target_1: number;
  target_2: number;
  stop_loss: number;
  expirado: number;
  win_rate: number;
};

export type ValidationEntry = {
  symbol: string;
  created_at: string;
  decision: string;
  cenario: string;
  entry_price: number;
  target_1: number;
  stop_loss: number;
  outcome: string;
  pnl_percent: number;
  tp1_hit_min: number | null;
  stop_hit_min: number | null;
  exit_price: number | null;
};

export type ValidationResponse = {
  date: string;
  summary: ValidationSummary;
  validations: ValidationEntry[];
};
