export type OnboardingStatus = {
  termsAccepted: boolean;
  termsAcceptedAt: string | null;
  assessmentCompleted: boolean;
};

export type AssessmentAnswers = {
  userName: string;
  investmentProfile: "preservacao" | "equilibrado" | "crescimento";
  investmentMode: "curto_prazo" | "medio_prazo" | "longo_prazo";
  experienceYears: "0_1" | "2_5" | "6_plus";
  riskToleranceLevel: "baixo" | "medio" | "alto";
  marketKnowledge: "basico" | "intermediario" | "avancado";
};

type ApiOnboardingStatus = {
  terms_accepted: boolean;
  terms_accepted_at: string | null;
  assessment_completed: boolean;
};

export function mapOnboardingStatus(input: ApiOnboardingStatus): OnboardingStatus {
  return {
    termsAccepted: Boolean(input.terms_accepted),
    termsAcceptedAt: input.terms_accepted_at,
    assessmentCompleted: Boolean(input.assessment_completed)
  };
}

export function getPostConsentRedirectPath(status: Pick<OnboardingStatus, "assessmentCompleted">): string {
  return status.assessmentCompleted ? "/dashboard" : "/onboarding/assessment";
}

export function isTermsSubmitDisabled(isAccepted: boolean, isSubmitting: boolean): boolean {
  return !isAccepted || isSubmitting;
}

export function isAssessmentStepActionDisabled(answer: string | null, isSubmitting: boolean): boolean {
  return !answer || isSubmitting;
}

export function buildAssessmentPayload(answers: AssessmentAnswers): {
  user_name: string;
  investment_profile: AssessmentAnswers["investmentProfile"];
  investment_mode: AssessmentAnswers["investmentMode"];
  experience_years: AssessmentAnswers["experienceYears"];
  risk_tolerance_level: AssessmentAnswers["riskToleranceLevel"];
  market_knowledge: AssessmentAnswers["marketKnowledge"];
  assessment_version: string;
  assessment_source: string;
} {
  return {
    user_name: answers.userName.trim(),
    investment_profile: answers.investmentProfile,
    investment_mode: answers.investmentMode,
    experience_years: answers.experienceYears,
    risk_tolerance_level: answers.riskToleranceLevel,
    market_knowledge: answers.marketKnowledge,
    assessment_version: "2026-03-07",
    assessment_source: "onboarding_assessment_wizard",
  };
}
