import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { AppHeader } from "@/components/app-header";

type OnboardingStatusResponse = {
  data?: {
    terms_accepted?: boolean;
    assessment_completed?: boolean;
  };
};

async function fetchOnboardingStatus(authToken: string): Promise<OnboardingStatusResponse["data"]> {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!baseUrl) {
    return undefined;
  }

  const response = await fetch(`${baseUrl}/api/v1/users/me/onboarding-status`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${authToken}`
    },
    cache: "no-store"
  });

  if (response.status === 401) {
    const cookieStore = await cookies();
    cookieStore.delete("auth_token");
    cookieStore.delete("user_role");
    cookieStore.delete("must_change_password");
    cookieStore.delete("terms_accepted");
    cookieStore.delete("assessment_completed");
    redirect("/login");
  }

  if (!response.ok) {
    return undefined;
  }

  const payload = (await response.json()) as OnboardingStatusResponse;
  return payload.data;
}

export default async function AuthLayout({ children }: { children: React.ReactNode }) {
  const cookieStore = await cookies();
  const authToken = cookieStore.get("auth_token")?.value;
  const role = cookieStore.get("user_role")?.value;

  if (!authToken) {
    redirect("/login");
  }

  const isTrader = role === "trader";
  if (!isTrader) {
    return (
      <div className="min-h-screen">
        <AppHeader />
        {children}
      </div>
    );
  }

  const onboardingStatus = await fetchOnboardingStatus(authToken);

  if (onboardingStatus?.terms_accepted === false) {
    redirect("/onboarding/terms");
  }

  if (onboardingStatus?.terms_accepted === true && onboardingStatus.assessment_completed === false) {
    redirect("/onboarding/assessment");
  }

  // Subscription gate (defense in depth)
  const subscriptionStatus = cookieStore.get("subscription_status")?.value;
  if (subscriptionStatus && subscriptionStatus !== "active") {
    redirect("/renovacao");
  }

  return (
    <div className="min-h-screen">
      <AppHeader />
      {children}
    </div>
  );
}
