import { describe, expect, it } from "vitest";

import {
  formatAssessmentDate,
  formatExperienceYears,
  formatInvestmentMode,
  formatInvestmentProfile,
  formatMarketKnowledge,
  formatRiskTolerance,
  getTraderLevelConfig,
  normalizeProfile,
} from "./profile";

describe("profile formatting helpers", () => {
  it("formats investment profile values to labels", () => {
    expect(formatInvestmentProfile("preservacao")).toBe("Preservacao de Capital");
    expect(formatInvestmentProfile("equilibrado")).toBe("Equilibrado");
    expect(formatInvestmentProfile("crescimento")).toBe("Crescimento");
    expect(formatInvestmentProfile(null)).toBe("—");
    expect(formatInvestmentProfile("unknown")).toBe("unknown");
  });

  it("formats investment mode values to labels", () => {
    expect(formatInvestmentMode("curto_prazo")).toBe("Curto Prazo");
    expect(formatInvestmentMode("medio_prazo")).toBe("Medio Prazo");
    expect(formatInvestmentMode("longo_prazo")).toBe("Longo Prazo");
    expect(formatInvestmentMode(null)).toBe("—");
  });

  it("formats experience years values to labels", () => {
    expect(formatExperienceYears("0_1")).toBe("0 a 1 ano");
    expect(formatExperienceYears("2_5")).toBe("2 a 5 anos");
    expect(formatExperienceYears("6_plus")).toBe("6+ anos");
    expect(formatExperienceYears(null)).toBe("—");
  });

  it("formats risk tolerance values to labels", () => {
    expect(formatRiskTolerance("baixo")).toBe("Baixo");
    expect(formatRiskTolerance("medio")).toBe("Medio");
    expect(formatRiskTolerance("alto")).toBe("Alto");
    expect(formatRiskTolerance(null)).toBe("—");
  });

  it("formats market knowledge values to labels", () => {
    expect(formatMarketKnowledge("basico")).toBe("Basico");
    expect(formatMarketKnowledge("intermediario")).toBe("Intermediario");
    expect(formatMarketKnowledge("avancado")).toBe("Avancado");
    expect(formatMarketKnowledge(null)).toBe("—");
  });

  it("returns correct trader level config", () => {
    const iniciante = getTraderLevelConfig("iniciante");
    expect(iniciante.label).toBe("Iniciante");
    expect(iniciante.color).toBe("text-caution");

    const intermediario = getTraderLevelConfig("intermediario");
    expect(intermediario.label).toBe("Intermediario");
    expect(intermediario.color).toBe("text-info");

    const avancado = getTraderLevelConfig("avancado");
    expect(avancado.label).toBe("Avancado");
    expect(avancado.color).toBe("text-profit");

    // null falls back to iniciante
    const fallback = getTraderLevelConfig(null);
    expect(fallback.label).toBe("Iniciante");
  });

  it("formats assessment date in pt-BR", () => {
    const result = formatAssessmentDate("2026-03-10T14:30:00Z");
    expect(result).toContain("2026");
    expect(result).not.toBe("—");

    expect(formatAssessmentDate(null)).toBe("—");
  });

  it("normalizes snake_case backend payload to camelCase UserProfile", () => {
    const raw = {
      user_name: "Alex",
      investment_profile: "crescimento",
      investment_mode: "curto_prazo",
      experience_years: "6_plus",
      risk_tolerance_level: "alto",
      market_knowledge: "avancado",
      trader_level: "avancado",
      assessment_completed: true,
      assessment_completed_at: "2026-03-10T14:00:00Z",
      education_profile_level: "avancado",
      mission_profile_level: "avancado",
    };

    const profile = normalizeProfile(raw);
    expect(profile.userName).toBe("Alex");
    expect(profile.investmentProfile).toBe("crescimento");
    expect(profile.investmentMode).toBe("curto_prazo");
    expect(profile.experienceYears).toBe("6_plus");
    expect(profile.riskToleranceLevel).toBe("alto");
    expect(profile.marketKnowledge).toBe("avancado");
    expect(profile.traderLevel).toBe("avancado");
    expect(profile.assessmentCompleted).toBe(true);
    expect(profile.assessmentCompletedAt).toBe("2026-03-10T14:00:00Z");
  });

  it("normalizes empty/missing fields gracefully", () => {
    const profile = normalizeProfile({});
    expect(profile.userName).toBeNull();
    expect(profile.traderLevel).toBeNull();
    expect(profile.assessmentCompleted).toBe(false);
  });
});
