import { create } from "zustand";

interface AuthState {
  accessToken: string | null;
  role: string | null;
  userId: number | null;
  setSession: (payload: { accessToken: string; role: string; userId: number }) => void;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  role: null,
  userId: null,
  setSession: ({ accessToken, role, userId }) => set({ accessToken, role, userId }),
  clearSession: () => set({ accessToken: null, role: null, userId: null }),
}));
