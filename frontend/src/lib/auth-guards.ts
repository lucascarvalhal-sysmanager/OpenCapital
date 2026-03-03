const PROTECTED_PREFIXES = ["/", "/admin", "/operator", "/support", "/trader", "/settings"];

export function isProtectedPath(pathname: string): boolean {
  if (
    pathname === "/login" ||
    pathname === "/access-revoked" ||
    pathname === "/terms" ||
    pathname === "/assessment"
  )
    return false;
  if (pathname === "/") return true;
  return PROTECTED_PREFIXES.some((prefix) =>
    prefix === "/" ? false : pathname === prefix || pathname.startsWith(`${prefix}/`)
  );
}

export function isRoleAllowed(pathname: string, role: string | null): boolean {
  if (!role) return false;
  if (pathname.startsWith("/admin")) return role === "admin";
  if (pathname.startsWith("/operator")) return role === "operador";
  if (pathname.startsWith("/support")) return role === "suporte";
  if (pathname.startsWith("/trader") || pathname === "/") return role === "trader";
  return true;
}
