export type OnboardingStatus = {
  termsAccepted: boolean;
  termsAcceptedAt: string | null;
  assessmentCompleted: boolean;
};

export type AssessmentAnswers = {
  experienceLevel: "experiencia_zero" | "alguma_experiencia" | "experiente";
  financialKnowledge: "baixo" | "medio" | "alto";
  riskTolerance: "conservador" | "moderado" | "agressivo";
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
  experience_level: AssessmentAnswers["experienceLevel"];
  financial_knowledge: AssessmentAnswers["financialKnowledge"];
  risk_tolerance: AssessmentAnswers["riskTolerance"];
  assessment_version: string;
  assessment_source: string;
} {
  return {
    experience_level: answers.experienceLevel,
    financial_knowledge: answers.financialKnowledge,
    risk_tolerance: answers.riskTolerance,
    assessment_version: "2026-03-07",
    assessment_source: "onboarding_assessment_wizard",
  };
}
