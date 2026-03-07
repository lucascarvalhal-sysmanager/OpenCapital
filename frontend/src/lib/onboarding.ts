export type OnboardingStatus = {
  termsAccepted: boolean;
  termsAcceptedAt: string | null;
  assessmentCompleted: boolean;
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
