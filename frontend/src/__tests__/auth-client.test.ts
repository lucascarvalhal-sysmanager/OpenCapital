import { beforeEach, describe, expect, it, vi } from "vitest";

import { acceptTerms, getAccessToken, login, logout } from "@/lib/auth";
import { useAuthStore } from "@/stores/auth-store";

const fetchMock = vi.fn();
vi.stubGlobal("fetch", fetchMock);

describe("auth client", () => {
  beforeEach(() => {
    fetchMock.mockReset();
    useAuthStore.getState().clearSession();
    document.cookie = "user_role=; Path=/; Max-Age=0; SameSite=Lax";
  });

  it("stores session on login", async () => {
    fetchMock.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        data: {
          access_token: "token123",
          role: "trader",
          user_id: 42,
          requires_terms_acceptance: true,
          requires_assessment: true,
        },
        error: null,
        meta: { timestamp: "2026-03-03T00:00:00Z", request_id: "r1" },
      }),
    });

    const result = await login("trader@example.com", "StrongPass123!");
    expect(getAccessToken()).toBe("token123");
    expect(useAuthStore.getState().role).toBe("trader");
    expect(useAuthStore.getState().userId).toBe(42);
    expect(useAuthStore.getState().requiresTermsAcceptance).toBe(true);
    expect(useAuthStore.getState().requiresAssessment).toBe(true);
    expect(result.requiresTermsAcceptance).toBe(true);
    expect(result.requiresAssessment).toBe(true);
    expect(document.cookie).not.toContain("access_revoked=1");
  });

  it("clears session on logout", async () => {
    useAuthStore.getState().setSession({
      accessToken: "token123",
      role: "trader",
      userId: 42,
      requiresTermsAcceptance: false,
      requiresAssessment: false,
    });
    fetchMock.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        data: { status: "logged_out" },
        error: null,
        meta: { timestamp: "2026-03-03T00:00:00Z", request_id: "r1" },
      }),
    });
    await logout("csrf");
    expect(getAccessToken()).toBeNull();
    expect(useAuthStore.getState().role).toBeNull();
    expect(document.cookie).not.toContain("access_revoked=1");
  });

  it("marks terms as accepted in session", async () => {
    useAuthStore.getState().setSession({
      accessToken: "token123",
      role: "trader",
      userId: 42,
      requiresTermsAcceptance: true,
      requiresAssessment: true,
    });
    document.cookie = "csrf_token=csrf123; Path=/; SameSite=Lax";
    fetchMock.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        data: { status: "accepted", requires_terms_acceptance: false },
        error: null,
        meta: { timestamp: "2026-03-03T00:00:00Z", request_id: "r1" },
      }),
    });

    await acceptTerms(true, true);
    expect(useAuthStore.getState().requiresTermsAcceptance).toBe(false);
  });
});
