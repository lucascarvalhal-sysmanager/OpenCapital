"use client";

import { create } from "zustand";

export type AppRole = "trader" | "operador" | "admin" | "suporte";

type AuthState = {
  uid: string | null;
  email: string | null;
  role: AppRole | null;
  subscription: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  mustChangePassword: boolean;
  setAuth: (payload: {
    uid: string;
    email: string | null;
    role: AppRole | null;
    subscription: string | null;
    mustChangePassword: boolean;
  }) => void;
  clearAuth: () => void;
  setLoading: (loading: boolean) => void;
};

const initialState = {
  uid: null,
  email: null,
  role: null,
  subscription: null,
  isAuthenticated: false,
  isLoading: true,
  mustChangePassword: false
} as const;

export const useAuthStore = create<AuthState>((set) => ({
  ...initialState,
  setAuth: ({ uid, email, role, subscription, mustChangePassword }) =>
    set({
      uid,
      email,
      role,
      subscription,
      mustChangePassword,
      isAuthenticated: true,
      isLoading: false
    }),
  clearAuth: () => set({ ...initialState, isLoading: false }),
  setLoading: (loading) => set({ isLoading: loading })
}));
