export type GuardCookies = {
  authToken?: string;
  role?: string;
  mustChangePassword?: boolean;
};

export function getRedirectPath(pathname: string, cookies: GuardCookies): string | null {
  const authToken = cookies.authToken;
  const role = cookies.role;
  const mustChangePassword = cookies.mustChangePassword === true;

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
    return mustChangePassword ? "/onboarding/password" : "/dashboard";
  }

  if (authToken && mustChangePassword && pathname !== "/onboarding/password") {
    return "/onboarding/password";
  }

  if (pathname.startsWith("/admin") && role !== "admin") {
    return "/dashboard";
  }

  if (pathname.startsWith("/operator") && role !== "operador") {
    return "/dashboard";
  }

  return null;
}
