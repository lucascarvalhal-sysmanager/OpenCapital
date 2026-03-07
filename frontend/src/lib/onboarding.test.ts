import { describe, expect, it } from "vitest";

import {
  buildAssessmentPayload,
  getPostConsentRedirectPath,
  isAssessmentStepActionDisabled,
  isTermsSubmitDisabled,
  mapOnboardingStatus
} from "./onboarding";

describe("onboarding helpers", () => {
  it("maps onboarding API payload to frontend shape", () => {
    expect(
      mapOnboardingStatus({
        terms_accepted: true,
        terms_accepted_at: "2026-03-07T10:00:00+00:00",
        assessment_completed: false
      })
    ).toEqual({
      termsAccepted: true,
      termsAcceptedAt: "2026-03-07T10:00:00+00:00",
      assessmentCompleted: false
    });
  });

  it("computes redirect after consent", () => {
    expect(getPostConsentRedirectPath({ assessmentCompleted: false })).toBe("/onboarding/assessment");
    expect(getPostConsentRedirectPath({ assessmentCompleted: true })).toBe("/dashboard");
  });

  it("keeps submit disabled unless checkbox is accepted", () => {
    expect(isTermsSubmitDisabled(false, false)).toBe(true);
    expect(isTermsSubmitDisabled(true, true)).toBe(true);
    expect(isTermsSubmitDisabled(true, false)).toBe(false);
  });

  it("disables assessment step action when answer is missing", () => {
    expect(isAssessmentStepActionDisabled(null, false)).toBe(true);
    expect(isAssessmentStepActionDisabled("alguma_experiencia", true)).toBe(true);
    expect(isAssessmentStepActionDisabled("alguma_experiencia", false)).toBe(false);
  });

  it("builds assessment API payload from wizard answers", () => {
    expect(
      buildAssessmentPayload({
        userName: "Alex",
        investmentProfile: "crescimento",
        investmentMode: "medio_prazo",
        experienceYears: "2_5",
        riskToleranceLevel: "alto",
        marketKnowledge: "intermediario",
      })
    ).toEqual({
      user_name: "Alex",
      investment_profile: "crescimento",
      investment_mode: "medio_prazo",
      experience_years: "2_5",
      risk_tolerance_level: "alto",
      market_knowledge: "intermediario",
      assessment_version: "2026-03-07",
      assessment_source: "onboarding_assessment_wizard"
    });
  });
});
