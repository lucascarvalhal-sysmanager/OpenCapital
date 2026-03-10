export type GuardCookies = {
  authToken?: string;
  role?: string;
  mustChangePassword?: boolean;
  termsAccepted?: boolean;
  assessmentCompleted?: boolean;
};

function getHomePathByRole(role?: string): string {
  if (role === "admin") return "/admin";
  if (role === "operador") return "/operator";
  return "/dashboard";
}

export function getRedirectPath(pathname: string, cookies: GuardCookies, searchParams?: string): string | null {
  const authToken = cookies.authToken;
  const role = cookies.role;
  const isTrader = role === "trader";
  const mustChangePassword = cookies.mustChangePassword === true;
  const termsAccepted = cookies.termsAccepted;
  const assessmentCompleted = cookies.assessmentCompleted;

  const isProtectedPath =
    pathname === "/" ||
    pathname.startsWith("/dashboard") ||
    pathname.startsWith("/agents") ||
    pathname.startsWith("/education") ||
    pathname.startsWith("/admin") ||
    pathname.startsWith("/operator") ||
    pathname.startsWith("/onboarding");

  if (isProtectedPath && !authToken) {
    return "/login";
  }

  if (authToken && pathname === "/") {
    return getHomePathByRole(role);
  }

  if (authToken && pathname === "/login") {
    if (mustChangePassword) {
      return "/onboarding/password";
    }
    if (isTrader && termsAccepted === false) {
      return "/onboarding/terms";
    }
    if (isTrader && termsAccepted === true && assessmentCompleted === false) {
      return "/onboarding/assessment";
    }
    return getHomePathByRole(role);
  }

  if (authToken && mustChangePassword && pathname !== "/onboarding/password") {
    return "/onboarding/password";
  }

  if (
    authToken &&
    isTrader &&
    termsAccepted === false &&
    (pathname.startsWith("/dashboard") || pathname.startsWith("/admin") || pathname.startsWith("/operator"))
  ) {
    return "/onboarding/terms";
  }

  if (
    authToken &&
    isTrader &&
    termsAccepted === true &&
    assessmentCompleted === false &&
    (pathname.startsWith("/dashboard") || pathname.startsWith("/admin") || pathname.startsWith("/operator"))
  ) {
    return "/onboarding/assessment";
  }

  if (authToken && isTrader && termsAccepted === true && pathname.startsWith("/onboarding/terms")) {
    return assessmentCompleted ? "/dashboard" : "/onboarding/assessment";
  }

  if (authToken && isTrader && assessmentCompleted === true && pathname.startsWith("/onboarding/assessment")) {
    // Allow redo when explicitly requested via ?redo query param
    const params = searchParams ? new URLSearchParams(searchParams) : null;
    if (!params?.has("redo")) {
      return "/dashboard";
    }
  }

  if (pathname.startsWith("/admin") && role && role !== "admin") {
    return "/dashboard";
  }

  if (pathname.startsWith("/operator") && role && role !== "operador") {
    return "/dashboard";
  }

  if (
    (pathname.startsWith("/dashboard") || pathname.startsWith("/agents") || pathname.startsWith("/education")) &&
    role &&
    role !== "trader"
  ) {
    return getHomePathByRole(role);
  }

  return null;
}
