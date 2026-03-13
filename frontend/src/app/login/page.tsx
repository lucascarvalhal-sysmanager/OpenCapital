"use client";

import { FirebaseError } from "firebase/app";
import { signInWithEmailAndPassword } from "firebase/auth";
import { ArrowRight, Loader2 } from "lucide-react";
import { Syne } from "next/font/google";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useMemo, useState } from "react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { NetworkBackground } from "@/components/login/network-background";
import { auth } from "@/lib/firebase";
import { cn } from "@/lib/utils";

const syne = Syne({
  subsets: ["latin"],
  display: "swap",
  weight: ["600", "700", "800"],
});

type AppRole = "trader" | "operador" | "admin" | "suporte";

function setCookie(name: string, value: string): void {
  document.cookie = `${name}=${encodeURIComponent(value)}; Path=/; SameSite=Lax`;
}

function clearCookie(name: string): void {
  document.cookie = `${name}=; Path=/; Max-Age=0; SameSite=Lax`;
}

function normalizeError(error: unknown): string {
  if (error instanceof FirebaseError) {
    return error.message;
  }
  return "Falha ao autenticar. Verifique suas credenciais e tente novamente.";
}

async function getOnboardingStatus(idToken: string): Promise<{
  termsAccepted: boolean;
  assessmentCompleted: boolean;
}> {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!baseUrl) {
    return { termsAccepted: false, assessmentCompleted: false };
  }

  try {
    const response = await fetch(`${baseUrl}/api/v1/users/me/onboarding-status`, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${idToken}`,
      },
    });
    if (!response.ok) {
      return { termsAccepted: false, assessmentCompleted: false };
    }

    const payload = (await response.json()) as {
      data?: {
        terms_accepted?: boolean;
        assessment_completed?: boolean;
      };
    };

    return {
      termsAccepted: Boolean(payload.data?.terms_accepted),
      assessmentCompleted: Boolean(payload.data?.assessment_completed),
    };
  } catch {
    return { termsAccepted: false, assessmentCompleted: false };
  }
}

function getHomePathByRole(role?: AppRole | null): string {
  if (role === "admin") return "/admin";
  if (role === "operador") return "/operator";
  return "/dashboard";
}

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [focused, setFocused] = useState<"email" | "password" | null>(null);

  const isDisabled = useMemo(() => isSubmitting || !email || !password, [email, isSubmitting, password]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      if (!auth) {
        throw new Error("Firebase nao configurado no frontend.");
      }
      const credential = await signInWithEmailAndPassword(auth, email, password);
      const idToken = await credential.user.getIdToken();
      const tokenResult = await credential.user.getIdTokenResult();
      const role = (tokenResult.claims.role as AppRole | undefined) ?? null;
      const mustChangePassword = Boolean(tokenResult.claims.must_change_password);

      setCookie("auth_token", idToken);
      if (role) {
        setCookie("user_role", role);
      } else {
        clearCookie("user_role");
      }
      setCookie("must_change_password", mustChangePassword ? "true" : "false");

      if (mustChangePassword) {
        router.replace("/onboarding/password");
        return;
      }

      if (role !== "admin" && role !== "operador") {
        const onboarding = await getOnboardingStatus(idToken);
        setCookie("terms_accepted", onboarding.termsAccepted ? "true" : "false");
        setCookie("assessment_completed", onboarding.assessmentCompleted ? "true" : "false");

        if (!onboarding.termsAccepted) {
          router.replace("/onboarding/terms");
          return;
        }
        if (!onboarding.assessmentCompleted) {
          router.replace("/onboarding/assessment");
          return;
        }
      }

      router.replace(getHomePathByRole(role));
    } catch (submitError) {
      setError(normalizeError(submitError));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="relative min-h-screen overflow-hidden">
      {/* Animated particle network background */}
      <NetworkBackground />

      {/* Noise texture overlay */}
      <div
        className="pointer-events-none fixed inset-0 z-0 opacity-[0.03]"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")`,
          backgroundRepeat: "repeat",
        }}
      />

      {/* Vignette */}
      <div
        className="pointer-events-none fixed inset-0 z-0"
        style={{
          background: "radial-gradient(ellipse at center, transparent 40%, rgba(0,0,0,0.5) 100%)",
        }}
      />

      {/* Content */}
      <div className="relative z-10 flex min-h-screen flex-col items-center justify-center px-5 py-10">
        {/* Logo + tagline */}
        <div className="mb-10 text-center animate-capital-reveal">
          <OpenCapitalLogo
            className="inline-flex items-center gap-3"
            textClassName={cn(
              "text-[28px] sm:text-[36px] tracking-[-0.03em] text-white",
              syne.className,
            )}
            markClassName="size-7 sm:size-9 text-signal-green"
          />
          <p className="mt-3 text-[13px] tracking-[0.2em] uppercase text-white/25">
            Plataforma de Investimentos Inteligentes
          </p>
        </div>

        {/* Login card — frosted glass */}
        <div
          className="w-full max-w-[400px] animate-capital-reveal"
          style={{ animationDelay: "200ms" }}
        >
          <div
            className="relative rounded-2xl border border-white/[0.06] p-8 sm:p-10"
            style={{
              background: "rgba(15, 15, 15, 0.7)",
              backdropFilter: "blur(40px) saturate(1.2)",
              boxShadow:
                "0 0 0 1px rgba(28, 124, 84, 0.05), 0 25px 60px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.03)",
            }}
          >
            {/* Green accent line at top */}
            <div className="absolute -top-px left-1/2 h-[2px] w-16 -translate-x-1/2 rounded-full bg-gradient-to-r from-transparent via-signal-green/60 to-transparent" />

            {/* Title */}
            <h1
              className={cn(
                "mb-1 text-[22px] text-white",
                syne.className,
              )}
            >
              Acessar conta
            </h1>
            <p className="mb-8 text-[13px] text-white/30">
              Entre com suas credenciais para continuar
            </p>

            {/* Form */}
            <form onSubmit={onSubmit} className="space-y-5">
              {/* Email */}
              <div className="space-y-2">
                <label
                  className="block text-[11px] font-medium uppercase tracking-[0.1em] text-white/40"
                  htmlFor="email"
                >
                  Email
                </label>
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  onFocus={() => setFocused("email")}
                  onBlur={() => setFocused(null)}
                  autoComplete="email"
                  placeholder="seu@email.com"
                  required
                  className={cn(
                    "h-12 w-full rounded-xl bg-white/[0.04] px-4 text-[14px] text-white placeholder:text-white/15 outline-none transition-all duration-300",
                    "border",
                    focused === "email"
                      ? "border-signal-green/40 shadow-[0_0_0_3px_rgba(28,124,84,0.08)]"
                      : "border-white/[0.06] hover:border-white/[0.1]",
                  )}
                />
              </div>

              {/* Password */}
              <div className="space-y-2">
                <label
                  className="block text-[11px] font-medium uppercase tracking-[0.1em] text-white/40"
                  htmlFor="password"
                >
                  Senha
                </label>
                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  onFocus={() => setFocused("password")}
                  onBlur={() => setFocused(null)}
                  autoComplete="current-password"
                  placeholder="••••••••"
                  required
                  className={cn(
                    "h-12 w-full rounded-xl bg-white/[0.04] px-4 text-[14px] text-white placeholder:text-white/15 outline-none transition-all duration-300",
                    "border",
                    focused === "password"
                      ? "border-signal-green/40 shadow-[0_0_0_3px_rgba(28,124,84,0.08)]"
                      : "border-white/[0.06] hover:border-white/[0.1]",
                  )}
                />
              </div>

              {/* Forgot password */}
              <div className="flex justify-end -mt-2">
                <Link
                  href="/forgot-password"
                  className="text-[12px] text-white/25 hover:text-white/40 transition-colors"
                >
                  Esqueceu a senha?
                </Link>
              </div>

              {/* Error */}
              {error && (
                <div className="rounded-lg border border-loss/20 bg-loss/5 px-4 py-3 text-[13px] text-loss/90 animate-capital-reveal">
                  {error}
                </div>
              )}

              {/* Submit */}
              <button
                type="submit"
                disabled={isDisabled}
                className={cn(
                  "group relative flex h-12 w-full items-center justify-center gap-2 rounded-xl text-[14px] font-semibold transition-all duration-300",
                  "outline-none focus-visible:ring-2 focus-visible:ring-signal-green/50 focus-visible:ring-offset-2 focus-visible:ring-offset-[#0A0A0A]",
                  isDisabled
                    ? "cursor-not-allowed bg-white/[0.04] text-white/20"
                    : "bg-signal-green text-white shadow-[0_4px_20px_rgba(28,124,84,0.3)] hover:bg-mint-glow hover:shadow-[0_4px_24px_rgba(42,157,110,0.35)] active:scale-[0.98]",
                )}
              >
                {isSubmitting ? (
                  <Loader2 className="size-5 animate-spin" />
                ) : (
                  <>
                    Entrar
                    <ArrowRight className="size-4 transition-transform duration-200 group-hover:translate-x-0.5" />
                  </>
                )}
              </button>
            </form>
          </div>
        </div>

        {/* Bottom status bar */}
        <div
          className="fixed bottom-0 left-0 right-0 flex items-center justify-center gap-6 border-t border-white/[0.03] bg-black/30 py-3 backdrop-blur-sm animate-capital-reveal"
          style={{ animationDelay: "600ms" }}
        >
          <div className="flex items-center gap-2">
            <span className="relative flex size-1.5">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-signal-green/60" />
              <span className="relative inline-flex size-1.5 rounded-full bg-signal-green" />
            </span>
            <span className="font-mono text-[10px] text-white/25">SISTEMA OPERACIONAL</span>
          </div>
          <span className="text-white/10">|</span>
          <span className="font-mono text-[10px] text-white/20">256-BIT SSL</span>
          <span className="text-white/10">|</span>
          <span className="font-mono text-[10px] text-white/20">v2.4</span>
        </div>
      </div>

    </main>
  );
}
