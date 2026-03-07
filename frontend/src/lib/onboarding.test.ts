import { describe, expect, it } from "vitest";

import { getPostConsentRedirectPath, isTermsSubmitDisabled, mapOnboardingStatus } from "./onboarding";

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
});
