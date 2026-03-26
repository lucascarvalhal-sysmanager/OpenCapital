"use client";

import { FirebaseError } from "firebase/app";
import { signInWithEmailAndPassword } from "firebase/auth";
import { ArrowLeft, ArrowRight, Eye, EyeOff, Loader2, Lock, Mail } from "lucide-react";
import { Syne } from "next/font/google";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useMemo, useState } from "react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { DeviceLimitModal } from "@/components/login/device-limit-modal";
import { NetworkBackground } from "@/components/login/network-background";
import { getOrCreateDeviceId } from "@/lib/device";
import { auth, ensurePersistence } from "@/lib/firebase";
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
  const [showPassword, setShowPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [focused, setFocused] = useState<"email" | "password" | null>(null);
  const [deviceLimitDevices, setDeviceLimitDevices] = useState<{ device_id: string; device_name: string; last_seen_at: string }[] | null>(null);

  useEffect(() => {
    getOrCreateDeviceId();
  }, []);

  const isDisabled = useMemo(() => isSubmitting || !email || !password, [email, isSubmitting, password]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      if (!auth) {
        throw new Error("Firebase nao configurado no frontend.");
      }
      try {
        await ensurePersistence();
      } catch (e) {
        console.warn("Failed to set persistence, proceeding with default:", e);
      }
      const credential = await signInWithEmailAndPassword(auth, email, password);
      const idToken = await credential.user.getIdToken();

      // Device check — before 2FA
      const baseUrl = process.env.NEXT_PUBLIC_API_URL;
      try {
        const deviceId = getOrCreateDeviceId();
        const deviceRes = await fetch(`${baseUrl}/api/v1/auth/verify-device`, {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${idToken}` },
          body: JSON.stringify({ device_id: deviceId, user_agent: navigator.userAgent }),
        });
        if (deviceRes.status === 403) {
          const devicePayload = await deviceRes.json().catch(() => ({}));
          if (devicePayload?.error?.code === "DEVICE_LIMIT_REACHED") {
            setDeviceLimitDevices(devicePayload?.error?.devices ?? []);
            return;
          }
        }
      } catch (e) {
        console.warn("Device check failed, proceeding:", e);
      }

      // Trigger 2FA verification
      const verifyResponse = await fetch(`${baseUrl}/api/v1/auth/verify-login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${idToken}`,
        },
      });

      if (!verifyResponse.ok) {
        const errorPayload = await verifyResponse.json().catch(() => ({}));
        throw new Error(errorPayload?.error?.detail ?? "Erro ao gerar codigo de verificacao");
      }

      const verifyData = await verifyResponse.json();
      sessionStorage.setItem("verify_code_id", verifyData.data.code_id);
      sessionStorage.setItem("verify_email", verifyData.data.email);
      sessionStorage.setItem("verify_id_token", idToken);

      router.replace("/login/verify");
    } catch (submitError) {
      setError(normalizeError(submitError));
    } finally {
      setIsSubmitting(false);
    }
  }

  if (deviceLimitDevices) {
    return <DeviceLimitModal devices={deviceLimitDevices} />;
  }

  return (
    <main className="relative flex min-h-screen overflow-hidden">
      {/* ═══ LEFT PANEL — branding + animated background ═══ */}
      <div className="relative hidden w-[55%] lg:block">
        <NetworkBackground />

        {/* Noise texture */}
        <div
          className="pointer-events-none absolute inset-0 z-[1] opacity-[0.03]"
          style={{
            backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")`,
            backgroundRepeat: "repeat",
          }}
        />

        {/* Vignette */}
        <div
          className="pointer-events-none absolute inset-0 z-[2]"
          style={{
            background: "radial-gradient(ellipse at center, transparent 30%, rgba(0,0,0,0.6) 100%)",
          }}
        />

        {/* Content overlay */}
        <div className="relative z-[3] flex h-full flex-col justify-between p-10">
          {/* Back button */}
          <Link
            href="/"
            className="inline-flex w-fit items-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-[12px] font-medium text-white/60 backdrop-blur-sm transition-all hover:border-white/20 hover:bg-white/10 hover:text-white"
          >
            <ArrowLeft className="size-3" />
            Voltar ao inicio
          </Link>

          {/* Center branding */}
          <div className="animate-capital-reveal">
            <OpenCapitalLogo
              className="inline-flex items-center gap-3"
              textClassName={cn(
                "text-[32px] sm:text-[40px] tracking-[-0.03em] text-white",
                syne.className,
              )}
              markClassName="size-8 sm:size-10 text-signal-green"
            />
            <p className="mt-4 max-w-md text-[15px] leading-relaxed text-white/30">
              Plataforma de investimentos inteligentes com agentes de IA para
              analise de mercado em tempo real.
            </p>

            {/* Feature highlights */}
            <div className="mt-8 flex flex-wrap gap-3">
              {["Agentes de IA", "Dados ao Vivo", "Open Finance"].map((f) => (
                <span
                  key={f}
                  className="rounded-full border border-white/[0.08] bg-white/[0.03] px-3 py-1 text-[11px] font-medium text-white/30"
                >
                  {f}
                </span>
              ))}
            </div>
          </div>

          {/* Bottom status */}
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              <span className="relative flex size-1.5">
                <span className="absolute inline-flex size-full animate-ping rounded-full bg-signal-green/60" />
                <span className="relative inline-flex size-1.5 rounded-full bg-signal-green" />
              </span>
              <span className="font-mono text-[10px] text-white/25">SISTEMA OPERACIONAL</span>
            </div>
            <span className="text-white/10">|</span>
            <span className="font-mono text-[10px] text-white/20">256-BIT SSL</span>
          </div>
        </div>
      </div>

      {/* ═══ RIGHT PANEL — login form ═══ */}
      <div className="relative flex w-full flex-col lg:w-[45%]"
        style={{ background: "linear-gradient(180deg, #0A0A0A 0%, #0D0D0D 50%, #0A0A0A 100%)" }}
      >
        {/* Mobile-only: back button + background */}
        <div className="lg:hidden">
          <div className="absolute inset-0 opacity-30">
            <NetworkBackground />
          </div>
          <div className="relative z-10 px-5 pt-5">
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-[12px] font-medium text-white/60 backdrop-blur-sm transition-all hover:border-white/20 hover:bg-white/10 hover:text-white"
            >
              <ArrowLeft className="size-3" />
              Voltar
            </Link>
          </div>
        </div>

        {/* Subtle border left */}
        <div className="absolute inset-y-0 left-0 hidden w-px bg-gradient-to-b from-transparent via-white/[0.06] to-transparent lg:block" />

        {/* Form area */}
        <div className="relative z-10 flex flex-1 flex-col items-center justify-center px-6 py-12 sm:px-12 lg:px-16">
          {/* Mobile logo */}
          <div className="mb-8 animate-capital-reveal lg:hidden">
            <OpenCapitalLogo
              className="inline-flex items-center gap-2.5"
              textClassName={cn(
                "text-[24px] tracking-[-0.03em] text-white",
                syne.className,
              )}
              markClassName="size-6 text-signal-green"
            />
          </div>

          {/* Login card */}
          <div className="w-full max-w-[380px] animate-capital-reveal" style={{ animationDelay: "150ms" }}>
            {/* Header */}
            <div className="mb-8">
              <h1 className={cn("text-[24px] text-white", syne.className)}>
                Bem-vindo de volta
              </h1>
              <p className="mt-2 text-[13px] text-white/30">
                Entre com suas credenciais para acessar a plataforma
              </p>
            </div>

            {/* Form */}
            <form onSubmit={onSubmit} className="space-y-5">
              {/* Email */}
              <div className="space-y-2">
                <label
                  className="block text-[11px] font-medium uppercase tracking-[0.1em] text-white/35"
                  htmlFor="email"
                >
                  Email
                </label>
                <div className="relative">
                  <Mail className="pointer-events-none absolute left-4 top-1/2 size-4 -translate-y-1/2 text-white/20" />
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
                      "h-12 w-full rounded-xl bg-white/[0.04] pl-11 pr-4 text-[14px] text-white placeholder:text-white/15 outline-none transition-all duration-300",
                      "border",
                      focused === "email"
                        ? "border-signal-green/40 shadow-[0_0_0_3px_rgba(28,124,84,0.1),0_0_20px_rgba(28,124,84,0.05)]"
                        : "border-white/[0.06] hover:border-white/[0.12]",
                    )}
                  />
                </div>
              </div>

              {/* Password */}
              <div className="space-y-2">
                <label
                  className="block text-[11px] font-medium uppercase tracking-[0.1em] text-white/35"
                  htmlFor="password"
                >
                  Senha
                </label>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-4 top-1/2 size-4 -translate-y-1/2 text-white/20" />
                  <input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    onFocus={() => setFocused("password")}
                    onBlur={() => setFocused(null)}
                    autoComplete="current-password"
                    placeholder="••••••••"
                    required
                    className={cn(
                      "h-12 w-full rounded-xl bg-white/[0.04] pl-11 pr-12 text-[14px] text-white placeholder:text-white/15 outline-none transition-all duration-300",
                      "border",
                      focused === "password"
                        ? "border-signal-green/40 shadow-[0_0_0_3px_rgba(28,124,84,0.1),0_0_20px_rgba(28,124,84,0.05)]"
                        : "border-white/[0.06] hover:border-white/[0.12]",
                    )}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-4 top-1/2 -translate-y-1/2 text-white/20 transition-colors hover:text-white/40"
                    tabIndex={-1}
                  >
                    {showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                  </button>
                </div>
              </div>

              {/* Forgot password */}
              <div className="flex justify-end">
                <Link
                  href="/forgot-password"
                  className="text-[12px] text-signal-green/50 transition-colors hover:text-signal-green/80"
                >
                  Esqueceu a senha?
                </Link>
              </div>

              {/* Error */}
              {error && (
                <div className="rounded-xl border border-loss/20 bg-loss/5 px-4 py-3 text-[13px] text-loss/90 animate-capital-reveal">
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
                    : "bg-signal-green text-white shadow-[0_4px_20px_rgba(28,124,84,0.3)] hover:bg-mint-glow hover:shadow-[0_4px_30px_rgba(42,157,110,0.4)] active:scale-[0.98]",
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

        {/* Bottom status — mobile only */}
        <div className="relative z-10 flex items-center justify-center gap-4 border-t border-white/[0.04] py-3 lg:hidden">
          <div className="flex items-center gap-2">
            <span className="relative flex size-1.5">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-signal-green/60" />
              <span className="relative inline-flex size-1.5 rounded-full bg-signal-green" />
            </span>
            <span className="font-mono text-[10px] text-white/25">OPERACIONAL</span>
          </div>
          <span className="text-white/10">|</span>
          <span className="font-mono text-[10px] text-white/20">256-BIT SSL</span>
        </div>
      </div>
    </main>
  );
}
