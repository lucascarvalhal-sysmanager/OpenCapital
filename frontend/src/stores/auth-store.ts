import { create } from "zustand";

interface AuthState {
  accessToken: string | null;
  role: string | null;
  userId: number | null;
  requiresTermsAcceptance: boolean;
  setSession: (payload: {
    accessToken: string;
    role: string;
    userId: number;
    requiresTermsAcceptance: boolean;
  }) => void;
  setRequiresTermsAcceptance: (value: boolean) => void;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  role: null,
  userId: null,
  requiresTermsAcceptance: false,
  setSession: ({ accessToken, role, userId, requiresTermsAcceptance }) =>
    set({ accessToken, role, userId, requiresTermsAcceptance }),
  setRequiresTermsAcceptance: (value) => set({ requiresTermsAcceptance: value }),
  clearSession: () =>
    set({
      accessToken: null,
      role: null,
      userId: null,
      requiresTermsAcceptance: false,
    }),
}));
