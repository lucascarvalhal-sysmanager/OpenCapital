import { describe, expect, it } from "vitest";

import { getRedirectPath } from "./route-guards";

describe("getRedirectPath", () => {
  it("redirects unauthenticated user from protected route to login", () => {
    expect(getRedirectPath("/dashboard", {})).toBe("/login");
  });

  it("redirects authenticated user from login to dashboard", () => {
    expect(getRedirectPath("/login", { authToken: "token", mustChangePassword: false })).toBe("/dashboard");
  });

  it("forces password onboarding when claim is enabled", () => {
    expect(getRedirectPath("/dashboard", { authToken: "token", mustChangePassword: true })).toBe(
      "/onboarding/password"
    );
  });

  it("blocks non-admin user from admin routes", () => {
    expect(getRedirectPath("/admin", { authToken: "token", role: "trader" })).toBe("/dashboard");
  });

  it("allows admin user into admin route", () => {
    expect(getRedirectPath("/admin", { authToken: "token", role: "admin" })).toBeNull();
  });

  it("blocks non-operator user from operator routes", () => {
    expect(getRedirectPath("/operator", { authToken: "token", role: "admin" })).toBe("/dashboard");
  });
});
