import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { AppHeader } from "@/components/app-header";

export default async function AdminLayout({ children }: { children: React.ReactNode }) {
  const cookieStore = await cookies();
  const authToken = cookieStore.get("auth_token")?.value;
  const role = cookieStore.get("user_role")?.value;

  if (!authToken) {
    redirect("/login");
  }

  if (role !== "admin") {
    redirect("/dashboard");
  }

  return (
    <div className="min-h-screen">
      <AppHeader />
      {children}
    </div>
  );
}
