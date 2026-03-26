import { NextResponse, type NextRequest } from "next/server";
import { getRedirectPath } from "./lib/route-guards";

function isPublicPath(pathname: string): boolean {
  return pathname.startsWith("/_next") || pathname.startsWith("/api") || pathname === "/favicon.ico";
}

export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;
  if (isPublicPath(pathname)) {
    return NextResponse.next();
  }

  const target = getRedirectPath(pathname, {
    authToken: request.cookies.get("auth_token")?.value,
    role: request.cookies.get("user_role")?.value,
    mustChangePassword: request.cookies.get("must_change_password")?.value === "true",
    termsAccepted: request.cookies.get("terms_accepted")?.value === "true",
    assessmentCompleted: request.cookies.get("assessment_completed")?.value === "true",
    subscriptionStatus: request.cookies.get("subscription_status")?.value
  }, request.nextUrl.search);
  if (target) {
    return NextResponse.redirect(new URL(target, request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"]
};
