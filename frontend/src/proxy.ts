import { NextRequest, NextResponse } from "next/server";

import { isProtectedPath, isRoleAllowed } from "@/lib/auth-guards";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function getSessionStatus(request: NextRequest): Promise<{
  ok: boolean;
  role: string | null;
  accessRevoked: boolean;
  requiresTermsAcceptance: boolean;
  requiresAssessment: boolean;
}> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/v1/auth/session-status`, {
      method: "GET",
      headers: {
        cookie: request.headers.get("cookie") ?? "",
      },
      cache: "no-store",
    });
    if (response.ok) {
      const body = await response.json();
      return {
        ok: true,
        role: body?.data?.role ?? null,
        accessRevoked: false,
        requiresTermsAcceptance: Boolean(body?.data?.requiresTermsAcceptance),
        requiresAssessment: Boolean(body?.data?.requiresAssessment),
      };
    }
    if (response.status === 403) {
      const body = await response.json().catch(() => null);
      const code = body?.error?.code;
      if (code === "ACCESS_REVOKED") {
        return {
          ok: false,
          role: null,
          accessRevoked: true,
          requiresTermsAcceptance: false,
          requiresAssessment: false,
        };
      }
    }
    return {
      ok: false,
      role: null,
      accessRevoked: false,
      requiresTermsAcceptance: false,
      requiresAssessment: false,
    };
  } catch {
    return {
      ok: false,
      role: null,
      accessRevoked: false,
      requiresTermsAcceptance: false,
      requiresAssessment: false,
    };
  }
}

export async function proxy(request: NextRequest) {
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

  const sessionStatus = await getSessionStatus(request);
  if (sessionStatus.accessRevoked) {
    const response = NextResponse.redirect(new URL("/access-revoked", request.url));
    response.cookies.set("access_revoked", "1", { path: "/", sameSite: "lax" });
    response.cookies.delete("user_role");
    return response;
  }
  if (!sessionStatus.ok) {
    return NextResponse.redirect(new URL("/login", request.url));
  }
  if (sessionStatus.requiresTermsAcceptance) {
    return NextResponse.redirect(new URL("/terms", request.url));
  }
  if (sessionStatus.requiresAssessment) {
    return NextResponse.redirect(new URL("/assessment", request.url));
  }

  const role = sessionStatus.role ?? request.cookies.get("user_role")?.value ?? null;
  if (!isRoleAllowed(pathname, role)) {
    return NextResponse.redirect(new URL("/", request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico).*)"],
};
