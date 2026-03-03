import { beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient, ApiClientError, toSnakeCase, toCamelCase } from "@/lib/api-client";
import { useAuthStore } from "@/stores/auth-store";

const fetchMock = vi.fn();
vi.stubGlobal("fetch", fetchMock);

describe("API Client - Case Conversion", () => {
  beforeEach(() => {
    fetchMock.mockReset();
    useAuthStore.getState().clearSession();
    useAuthStore.getState().setSession({
      accessToken: "token123",
      role: "trader",
      userId: 42,
      requiresTermsAcceptance: false,
    });
    document.cookie = "user_role=trader; Path=/; SameSite=Lax";
    document.cookie = "access_revoked=; Path=/; Max-Age=0; SameSite=Lax";
  });

  describe("toSnakeCase", () => {
    it("converts camelCase keys to snake_case", () => {
      const input = { userName: "alex", userId: 1 };
      const expected = { user_name: "alex", user_id: 1 };
      expect(toSnakeCase(input)).toEqual(expected);
    });

    it("handles nested objects", () => {
      const input = { userData: { firstName: "Alex", lastName: "G" } };
      const expected = { user_data: { first_name: "Alex", last_name: "G" } };
      expect(toSnakeCase(input)).toEqual(expected);
    });

    it("handles arrays of objects", () => {
      const input = [{ userId: 1 }, { userId: 2 }];
      const expected = [{ user_id: 1 }, { user_id: 2 }];
      expect(toSnakeCase(input)).toEqual(expected);
    });

    it("handles null and primitives", () => {
      expect(toSnakeCase(null)).toBeNull();
      expect(toSnakeCase("hello")).toBe("hello");
      expect(toSnakeCase(42)).toBe(42);
      expect(toSnakeCase(true)).toBe(true);
    });
  });

  describe("toCamelCase", () => {
    it("converts snake_case keys to camelCase", () => {
      const input = { user_name: "alex", user_id: 1 };
      const expected = { userName: "alex", userId: 1 };
      expect(toCamelCase(input)).toEqual(expected);
    });

    it("handles nested objects", () => {
      const input = { user_data: { first_name: "Alex", last_name: "G" } };
      const expected = { userData: { firstName: "Alex", lastName: "G" } };
      expect(toCamelCase(input)).toEqual(expected);
    });

    it("handles arrays of objects", () => {
      const input = [{ user_id: 1 }, { user_id: 2 }];
      const expected = [{ userId: 1 }, { userId: 2 }];
      expect(toCamelCase(input)).toEqual(expected);
    });

    it("handles null and primitives", () => {
      expect(toCamelCase(null)).toBeNull();
      expect(toCamelCase("hello")).toBe("hello");
      expect(toCamelCase(42)).toBe(42);
    });
  });

  describe("bidirectional conversion", () => {
    it("roundtrips correctly", () => {
      const original = {
        userId: 1,
        userName: "alex",
        accountData: {
          riskLevel: "moderate",
          createdAt: "2026-01-01",
        },
      };
      const snake = toSnakeCase(original);
      const back = toCamelCase(snake);
      expect(back).toEqual(original);
    });
  });

  describe("error handling", () => {
    it("throws structured ApiClientError", async () => {
      fetchMock.mockResolvedValueOnce({
        ok: false,
        status: 401,
        statusText: "Unauthorized",
        json: async () => ({
          data: null,
          error: { code: "UNAUTHORIZED", detail: "Invalid token" },
          meta: { timestamp: "2026-03-03T00:00:00Z", request_id: "r1" },
        }),
      });

      await expect(apiClient("/api/v1/auth/me")).rejects.toBeInstanceOf(ApiClientError);
    });

    it("clears local session and redirects on ACCESS_REVOKED", async () => {
      const assignSpy = vi.fn();
      Object.defineProperty(window, "location", {
        value: { assign: assignSpy },
        configurable: true,
      });

      fetchMock.mockResolvedValueOnce({
        ok: false,
        status: 403,
        statusText: "Forbidden",
        json: async () => ({
          data: null,
          error: {
            code: "ACCESS_REVOKED",
            detail: "Access revoked due to inactive subscription",
          },
          meta: { timestamp: "2026-03-03T00:00:00Z", request_id: "r1" },
        }),
      });

      await expect(apiClient("/api/v1/trader/portfolio")).rejects.toBeInstanceOf(ApiClientError);
      expect(useAuthStore.getState().accessToken).toBeNull();
      expect(document.cookie).toContain("access_revoked=1");
      expect(assignSpy).toHaveBeenCalledWith("/access-revoked");
    });
  });
});
