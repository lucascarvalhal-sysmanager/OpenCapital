import { describe, expect, it } from "vitest";

import { getRedirectPath } from "./route-guards";

describe("getRedirectPath", () => {
  it("redirects unauthenticated user from protected route to login", () => {
    expect(getRedirectPath("/dashboard", {})).toBe("/login");
  });

  it("redirects authenticated user from login to dashboard", () => {
    expect(getRedirectPath("/login", { authToken: "token", mustChangePassword: false })).toBe("/dashboard");
  });

  it("redirects authenticated admin from login to admin home", () => {
    expect(getRedirectPath("/login", { authToken: "token", role: "admin", mustChangePassword: false })).toBe(
      "/admin"
    );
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

  it("does not force onboarding for admin users and sends to admin home", () => {
    expect(
      getRedirectPath("/dashboard", {
        authToken: "token",
        role: "admin",
        mustChangePassword: false,
        termsAccepted: false,
        assessmentCompleted: false
      })
    ).toBe("/admin");
  });

  it("redirects admin away from trader dashboard", () => {
    expect(getRedirectPath("/dashboard", { authToken: "token", role: "admin" })).toBe("/admin");
  });

  it("redirects admin away from trader education area", () => {
    expect(getRedirectPath("/education/live", { authToken: "token", role: "admin" })).toBe("/admin");
  });

  it("redirects admin away from trader agents area", () => {
    expect(getRedirectPath("/agents", { authToken: "token", role: "admin" })).toBe("/admin");
  });

  it("forces terms onboarding before protected areas", () => {
    expect(
      getRedirectPath("/dashboard", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: false
      })
    ).toBe("/onboarding/terms");
  });

  it("keeps terms route accessible while terms are pending", () => {
    expect(
      getRedirectPath("/onboarding/terms", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: false
      })
    ).toBeNull();
  });

  it("redirects accepted users away from terms to assessment when pending", () => {
    expect(
      getRedirectPath("/onboarding/terms", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: true,
        assessmentCompleted: false
      })
    ).toBe("/onboarding/assessment");
  });

  it("forces assessment onboarding before dashboard when terms already accepted", () => {
    expect(
      getRedirectPath("/dashboard", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: true,
        assessmentCompleted: false
      })
    ).toBe("/onboarding/assessment");
  });

  it("keeps assessment route accessible while assessment is pending", () => {
    expect(
      getRedirectPath("/onboarding/assessment", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: true,
        assessmentCompleted: false
      })
    ).toBeNull();
  });

  it("redirects completed users away from assessment route", () => {
    expect(
      getRedirectPath("/onboarding/assessment", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: true,
        assessmentCompleted: true
      })
    ).toBe("/dashboard");
  });

  it("keeps agents route accessible for authenticated trader", () => {
    expect(
      getRedirectPath("/agents", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: true,
        assessmentCompleted: true
      })
    ).toBeNull();
  });

  it("does not redirect authenticated user without role from dashboard (avoid redirect loop)", () => {
    expect(getRedirectPath("/dashboard", { authToken: "token" })).toBeNull();
  });

  it("allows unauthenticated user to access root page (institutional)", () => {
    expect(getRedirectPath("/", {})).toBeNull();
  });

  it("redirects authenticated user from root to their home", () => {
    expect(getRedirectPath("/", { authToken: "token", role: "trader" })).toBe("/dashboard");
  });

  it("redirects authenticated admin from root to admin home", () => {
    expect(getRedirectPath("/", { authToken: "token", role: "admin" })).toBe("/admin");
  });

  it("allows assessment redo when ?redo query param is present", () => {
    expect(
      getRedirectPath("/onboarding/assessment", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: true,
        assessmentCompleted: true
      }, "?redo")
    ).toBeNull();
  });

  // --- Subscription gate tests ---

  it("redirects trader with expired subscription to /renovacao", () => {
    expect(
      getRedirectPath("/dashboard", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: true,
        assessmentCompleted: true,
        subscriptionStatus: "expired",
      })
    ).toBe("/renovacao");
  });

  it("redirects trader with cancelled subscription to /renovacao", () => {
    expect(
      getRedirectPath("/agents", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: true,
        assessmentCompleted: true,
        subscriptionStatus: "cancelled",
      })
    ).toBe("/renovacao");
  });

  it("allows trader with active subscription to access dashboard", () => {
    expect(
      getRedirectPath("/dashboard", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: true,
        assessmentCompleted: true,
        subscriptionStatus: "active",
      })
    ).toBeNull();
  });

  it("allows trader without subscription cookie (still loading)", () => {
    expect(
      getRedirectPath("/dashboard", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: true,
        assessmentCompleted: true,
      })
    ).toBeNull();
  });

  it("allows expired trader to access /renovacao", () => {
    expect(
      getRedirectPath("/renovacao", {
        authToken: "token",
        role: "trader",
        subscriptionStatus: "expired",
      })
    ).toBeNull();
  });

  it("allows expired trader to access /profile", () => {
    expect(
      getRedirectPath("/profile", {
        authToken: "token",
        role: "trader",
        subscriptionStatus: "expired",
      })
    ).toBeNull();
  });

  it("redirects active trader from /renovacao to /dashboard", () => {
    expect(
      getRedirectPath("/renovacao", {
        authToken: "token",
        role: "trader",
        mustChangePassword: false,
        termsAccepted: true,
        assessmentCompleted: true,
        subscriptionStatus: "active",
      })
    ).toBe("/dashboard");
  });

  it("does not apply subscription gate to admin", () => {
    expect(
      getRedirectPath("/admin", {
        authToken: "token",
        role: "admin",
        subscriptionStatus: "none",
      })
    ).toBeNull();
  });
});
