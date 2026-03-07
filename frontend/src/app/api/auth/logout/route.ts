import { cookies } from "next/headers";
import { NextResponse } from "next/server";

export async function GET(request: Request) {
  const cookieStore = await cookies();
  cookieStore.delete("auth_token");
  cookieStore.delete("user_role");
  cookieStore.delete("must_change_password");
  cookieStore.delete("terms_accepted");
  cookieStore.delete("assessment_completed");

  const url = new URL("/login", request.url);
  return NextResponse.redirect(url);
}
