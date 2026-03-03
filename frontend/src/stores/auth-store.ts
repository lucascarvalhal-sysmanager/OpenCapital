import { create } from "zustand";

interface AuthState {
  accessToken: string | null;
  role: string | null;
  userId: number | null;
  requiresTermsAcceptance: boolean;
  requiresAssessment: boolean;
  assessmentLevel: string | null;
  setSession: (payload: {
    accessToken: string;
    role: string;
    userId: number;
    requiresTermsAcceptance: boolean;
    requiresAssessment: boolean;
    assessmentLevel?: string | null;
  }) => void;
  setRequiresTermsAcceptance: (value: boolean) => void;
  setRequiresAssessment: (value: boolean) => void;
  setAssessmentLevel: (value: string | null) => void;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  role: null,
  userId: null,
  requiresTermsAcceptance: false,
  requiresAssessment: false,
  assessmentLevel: null,
  setSession: ({
    accessToken,
    role,
    userId,
    requiresTermsAcceptance,
    requiresAssessment,
    assessmentLevel = null,
  }) =>
    set({
      accessToken,
      role,
      userId,
      requiresTermsAcceptance,
      requiresAssessment,
      assessmentLevel,
    }),
  setRequiresTermsAcceptance: (value) => set({ requiresTermsAcceptance: value }),
  setRequiresAssessment: (value) => set({ requiresAssessment: value }),
  setAssessmentLevel: (value) => set({ assessmentLevel: value }),
  clearSession: () =>
    set({
      accessToken: null,
      role: null,
      userId: null,
      requiresTermsAcceptance: false,
      requiresAssessment: false,
      assessmentLevel: null,
    }),
}));
