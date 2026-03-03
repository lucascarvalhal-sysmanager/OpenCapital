import { describe, expect, it } from "vitest";

import { isProtectedPath, isRoleAllowed } from "@/lib/auth-guards";

describe("auth guards", () => {
  it("marks dashboard and role areas as protected", () => {
    expect(isProtectedPath("/")).toBe(true);
    expect(isProtectedPath("/admin")).toBe(true);
    expect(isProtectedPath("/operator/panel")).toBe(true);
    expect(isProtectedPath("/support/history")).toBe(true);
    expect(isProtectedPath("/settings")).toBe(true);
    expect(isProtectedPath("/login")).toBe(false);
    expect(isProtectedPath("/access-revoked")).toBe(false);
    expect(isProtectedPath("/terms")).toBe(false);
    expect(isProtectedPath("/assessment")).toBe(false);
  });

  it("enforces role access per route", () => {
    expect(isRoleAllowed("/admin", "admin")).toBe(true);
    expect(isRoleAllowed("/admin", "trader")).toBe(false);
    expect(isRoleAllowed("/operator", "operador")).toBe(true);
    expect(isRoleAllowed("/support", "suporte")).toBe(true);
    expect(isRoleAllowed("/", "trader")).toBe(true);
  });
});
