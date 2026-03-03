import { NextRequest, NextResponse } from "next/server";

import { isProtectedPath, isRoleAllowed } from "@/lib/auth-guards";

export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;
  if (pathname === "/access-revoked") {
    return NextResponse.next();
  }
  if (!isProtectedPath(pathname)) {
    return NextResponse.next();
  }

  const accessRevoked = request.cookies.get("access_revoked")?.value === "1";
  if (accessRevoked) {
    return NextResponse.redirect(new URL("/access-revoked", request.url));
  }

  const refreshToken = request.cookies.get("refresh_token")?.value;
  if (!refreshToken) {
    const url = new URL("/login", request.url);
    return NextResponse.redirect(url);
  }

  const role = request.cookies.get("user_role")?.value ?? null;
  if (!isRoleAllowed(pathname, role)) {
    return NextResponse.redirect(new URL("/", request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
