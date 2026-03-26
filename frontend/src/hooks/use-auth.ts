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

function clearOnboardingCookies(): void {
  clearCookie("terms_accepted");
  clearCookie("assessment_completed");
}

async function syncOnboardingCookies(idToken: string): Promise<void> {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!baseUrl) {
    clearOnboardingCookies();
    return;
  }

  try {
    const response = await fetch(`${baseUrl}/api/v1/users/me/onboarding-status`, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${idToken}`
      }
    });

    if (!response.ok) {
      clearOnboardingCookies();
      return;
    }

    const payload = (await response.json()) as {
      data?: {
        terms_accepted?: boolean;
        assessment_completed?: boolean;
      };
    };

    setCookie("terms_accepted", payload.data?.terms_accepted ? "true" : "false");
    setCookie("assessment_completed", payload.data?.assessment_completed ? "true" : "false");
  } catch {
    clearOnboardingCookies();
  }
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
        clearCookie("subscription_status");
        clearOnboardingCookies();
        clearAuth();
        return;
      }

      const idToken = await user.getIdToken();
      const tokenResult = await user.getIdTokenResult();
      const role = (tokenResult.claims.role as AppRole | undefined) ?? null;
      const mustChangePassword = Boolean(tokenResult.claims.must_change_password);
      const subscription = (tokenResult.claims.subscription as string | undefined) ?? null;

      setCookie("auth_token", idToken);
      if (role) {
        setCookie("user_role", role);
      } else {
        clearCookie("user_role");
      }
      setCookie("must_change_password", mustChangePassword ? "true" : "false");
      setCookie("subscription_status", subscription ?? "none");

      await syncOnboardingCookies(idToken);

      setAuth({
        uid: user.uid,
        email: user.email,
        role,
        subscription,
        mustChangePassword
      });
    });

    return () => unsubscribe();
  }, [clearAuth, setAuth, setLoading]);

  return useAuthStore();
}
