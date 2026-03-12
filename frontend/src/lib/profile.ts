/* ─── User Profile Types & Formatting Helpers ─── */

export type TraderLevel = "iniciante" | "intermediario" | "avancado";

export type UserProfile = {
  userName: string | null;
  investmentProfile: string | null;
  investmentMode: string | null;
  experienceYears: string | null;
  riskToleranceLevel: string | null;
  marketKnowledge: string | null;
  traderLevel: TraderLevel | null;
  assessmentCompleted: boolean;
  assessmentCompletedAt: string | null;
  educationProfileLevel: string | null;
  missionProfileLevel: string | null;
  lgpdConsent: boolean | null;
  lgpdConsentAt: string | null;
  lgpdConsentVersion: string | null;
  lgpdConsentRevokedAt: string | null;
};

/** Raw payload from backend (snake_case) */
export type UserProfileRaw = {
  user_name?: string | null;
  investment_profile?: string | null;
  investment_mode?: string | null;
  experience_years?: string | null;
  risk_tolerance_level?: string | null;
  market_knowledge?: string | null;
  trader_level?: string | null;
  assessment_completed?: boolean;
  assessment_completed_at?: string | null;
  education_profile_level?: string | null;
  mission_profile_level?: string | null;
  lgpd_consent?: boolean | null;
  lgpd_consent_at?: string | null;
  lgpd_consent_version?: string | null;
  lgpd_consent_revoked_at?: string | null;
};

export function normalizeProfile(raw: UserProfileRaw): UserProfile {
  return {
    userName: raw.user_name ?? null,
    investmentProfile: raw.investment_profile ?? null,
    investmentMode: raw.investment_mode ?? null,
    experienceYears: raw.experience_years ?? null,
    riskToleranceLevel: raw.risk_tolerance_level ?? null,
    marketKnowledge: raw.market_knowledge ?? null,
    traderLevel: (raw.trader_level as TraderLevel) ?? null,
    assessmentCompleted: Boolean(raw.assessment_completed),
    assessmentCompletedAt: raw.assessment_completed_at ?? null,
    educationProfileLevel: raw.education_profile_level ?? null,
    missionProfileLevel: raw.mission_profile_level ?? null,
    lgpdConsent: raw.lgpd_consent ?? null,
    lgpdConsentAt: raw.lgpd_consent_at ?? null,
    lgpdConsentVersion: raw.lgpd_consent_version ?? null,
    lgpdConsentRevokedAt: raw.lgpd_consent_revoked_at ?? null,
  };
}

/* ─── Label Maps ─── */

const INVESTMENT_PROFILE_LABELS: Record<string, string> = {
  preservacao: "Preservacao de Capital",
  equilibrado: "Equilibrado",
  crescimento: "Crescimento",
};

const INVESTMENT_MODE_LABELS: Record<string, string> = {
  curto_prazo: "Curto Prazo",
  medio_prazo: "Medio Prazo",
  longo_prazo: "Longo Prazo",
};

const EXPERIENCE_YEARS_LABELS: Record<string, string> = {
  "0_1": "0 a 1 ano",
  "2_5": "2 a 5 anos",
  "6_plus": "6+ anos",
};

const RISK_TOLERANCE_LABELS: Record<string, string> = {
  baixo: "Baixo",
  medio: "Medio",
  alto: "Alto",
};

const MARKET_KNOWLEDGE_LABELS: Record<string, string> = {
  basico: "Basico",
  intermediario: "Intermediario",
  avancado: "Avancado",
};

/* ─── Trader Level Config ─── */

type TraderLevelConfig = {
  label: string;
  color: string;
  bg: string;
  border: string;
};

const TRADER_LEVEL_CONFIG: Record<TraderLevel, TraderLevelConfig> = {
  iniciante: {
    label: "Iniciante",
    color: "text-caution",
    bg: "bg-caution/10",
    border: "border-caution/30",
  },
  intermediario: {
    label: "Intermediario",
    color: "text-info",
    bg: "bg-info/10",
    border: "border-info/30",
  },
  avancado: {
    label: "Avancado",
    color: "text-profit",
    bg: "bg-profit/10",
    border: "border-profit/30",
  },
};

/* ─── Formatting Functions ─── */

export function formatInvestmentProfile(value: string | null): string {
  return value ? (INVESTMENT_PROFILE_LABELS[value] ?? value) : "—";
}

export function formatInvestmentMode(value: string | null): string {
  return value ? (INVESTMENT_MODE_LABELS[value] ?? value) : "—";
}

export function formatExperienceYears(value: string | null): string {
  return value ? (EXPERIENCE_YEARS_LABELS[value] ?? value) : "—";
}

export function formatRiskTolerance(value: string | null): string {
  return value ? (RISK_TOLERANCE_LABELS[value] ?? value) : "—";
}

export function formatMarketKnowledge(value: string | null): string {
  return value ? (MARKET_KNOWLEDGE_LABELS[value] ?? value) : "—";
}

export function getTraderLevelConfig(level: TraderLevel | null): TraderLevelConfig {
  return level ? (TRADER_LEVEL_CONFIG[level] ?? TRADER_LEVEL_CONFIG.iniciante) : TRADER_LEVEL_CONFIG.iniciante;
}

export function formatAssessmentDate(isoDate: string | null): string {
  if (!isoDate) return "—";
  return new Date(isoDate).toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "long",
    year: "numeric",
  });
}
