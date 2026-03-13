import { cookies, headers } from "next/headers";
import { type NextRequest, NextResponse } from "next/server";

export async function GET(request: NextRequest) {
  const cookieStore = await cookies();
  cookieStore.delete("auth_token");
  cookieStore.delete("user_role");
  cookieStore.delete("must_change_password");
  cookieStore.delete("terms_accepted");
  cookieStore.delete("assessment_completed");

  const hdrs = await headers();
  const forwardedHost = hdrs.get("x-forwarded-host");
  const forwardedProto = hdrs.get("x-forwarded-proto") ?? "https";

  // In production (Cloud Run), use x-forwarded-host which has the real domain.
  // Fallback to request.url for local dev where forwarded headers don't exist.
  if (forwardedHost) {
    return NextResponse.redirect(`${forwardedProto}://${forwardedHost}/login`);
  }

  return NextResponse.redirect(new URL("/login", request.url));
}
