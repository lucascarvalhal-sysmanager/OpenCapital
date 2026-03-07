"use client";

import { onAuthStateChanged } from "firebase/auth";
import { useEffect } from "react";

import { auth } from "../lib/firebase";
import { type AppRole, useAuthStore } from "../stores/auth-store";

function setCookie(name: string, value: string): void {
  document.cookie = `${name}=${encodeURIComponent(value)}; Path=/; SameSite=Lax`;
}

function clearCookie(name: string): void {
  document.cookie = `${name}=; Path=/; Max-Age=0; SameSite=Lax`;
}

export function useAuth() {
  const setAuth = useAuthStore((state) => state.setAuth);
  const clearAuth = useAuthStore((state) => state.clearAuth);
  const setLoading = useAuthStore((state) => state.setLoading);

  useEffect(() => {
    if (!auth) {
      clearAuth();
      setLoading(false);
      return;
    }

    setLoading(true);

    const unsubscribe = onAuthStateChanged(auth, async (user) => {
      if (!user) {
        clearCookie("auth_token");
        clearCookie("user_role");
        clearCookie("must_change_password");
        clearAuth();
        return;
      }

      const idToken = await user.getIdToken();
      const tokenResult = await user.getIdTokenResult();
      const role = (tokenResult.claims.role as AppRole | undefined) ?? null;
      const mustChangePassword = Boolean(tokenResult.claims.must_change_password);

      setCookie("auth_token", idToken);
      if (role) {
        setCookie("user_role", role);
      } else {
        clearCookie("user_role");
      }
      setCookie("must_change_password", mustChangePassword ? "true" : "false");

      setAuth({
        uid: user.uid,
        email: user.email,
        role,
        mustChangePassword
      });
    });

    return () => unsubscribe();
  }, [clearAuth, setAuth, setLoading]);

  return useAuthStore();
}
