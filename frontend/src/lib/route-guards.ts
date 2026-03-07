export type GuardCookies = {
  authToken?: string;
  role?: string;
  mustChangePassword?: boolean;
  termsAccepted?: boolean;
  assessmentCompleted?: boolean;
};

export function getRedirectPath(pathname: string, cookies: GuardCookies): string | null {
  const authToken = cookies.authToken;
  const role = cookies.role;
  const mustChangePassword = cookies.mustChangePassword === true;
  const termsAccepted = cookies.termsAccepted;
  const assessmentCompleted = cookies.assessmentCompleted;

  const isProtectedPath =
    pathname === "/" ||
    pathname.startsWith("/dashboard") ||
    pathname.startsWith("/admin") ||
    pathname.startsWith("/operator") ||
    pathname.startsWith("/onboarding");

  if (isProtectedPath && !authToken) {
    return "/login";
  }

  if (authToken && pathname === "/") {
    return "/dashboard";
  }

  if (authToken && pathname === "/login") {
    if (mustChangePassword) {
      return "/onboarding/password";
    }
    if (termsAccepted === false) {
      return "/onboarding/terms";
    }
    if (termsAccepted === true && assessmentCompleted === false) {
      return "/onboarding/assessment";
    }
    return "/dashboard";
  }

  if (authToken && mustChangePassword && pathname !== "/onboarding/password") {
    return "/onboarding/password";
  }

  if (
    authToken &&
    termsAccepted === false &&
    (pathname.startsWith("/dashboard") || pathname.startsWith("/admin") || pathname.startsWith("/operator"))
  ) {
    return "/onboarding/terms";
  }

  if (
    authToken &&
    termsAccepted === true &&
    assessmentCompleted === false &&
    (pathname.startsWith("/dashboard") || pathname.startsWith("/admin") || pathname.startsWith("/operator"))
  ) {
    return "/onboarding/assessment";
  }

  if (authToken && termsAccepted === true && pathname.startsWith("/onboarding/terms")) {
    return assessmentCompleted ? "/dashboard" : "/onboarding/assessment";
  }

  if (authToken && assessmentCompleted === true && pathname.startsWith("/onboarding/assessment")) {
    return "/dashboard";
  }

  if (pathname.startsWith("/admin") && role !== "admin") {
    return "/dashboard";
  }

  if (pathname.startsWith("/operator") && role !== "operador") {
    return "/dashboard";
  }

  return null;
}
