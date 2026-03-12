import { cookies, headers } from "next/headers";
import { type NextRequest, NextResponse } from "next/server";

export async function GET(request: NextRequest) {
  const cookieStore = await cookies();
  cookieStore.delete("auth_token");
  cookieStore.delete("user_role");
  cookieStore.delete("must_change_password");
  cookieStore.delete("terms_accepted");
  cookieStore.delete("assessment_completed");

  // Use forwarded host/proto to build the correct redirect URL in production
  // (request.nextUrl may resolve to the internal server address)
  const hdrs = await headers();
  const forwardedHost = hdrs.get("x-forwarded-host") ?? hdrs.get("host") ?? request.nextUrl.host;
  const forwardedProto = hdrs.get("x-forwarded-proto") ?? request.nextUrl.protocol.replace(":", "");
  const redirectUrl = `${forwardedProto}://${forwardedHost}/login`;
  return NextResponse.redirect(redirectUrl);
}
