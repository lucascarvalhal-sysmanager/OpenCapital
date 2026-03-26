"use client";

import { Loader2, Mail, ShieldCheck } from "lucide-react";
import { Syne } from "next/font/google";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";

import { NetworkBackground } from "@/components/login/network-background";
import { VerificationCodeInput } from "@/components/login/verification-code-input";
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

function getHomePathByRole(role?: AppRole | null): string {
  if (role === "admin") return "/admin";
  if (role === "operador") return "/operator";
  return "/dashboard";
}

async function getOnboardingStatus(idToken: string): Promise<{
  termsAccepted: boolean;
  assessmentCompleted: boolean;
}> {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!baseUrl) return { termsAccepted: false, assessmentCompleted: false };
  try {
    const response = await fetch(`${baseUrl}/api/v1/users/me/onboarding-status`, {
      method: "GET",
      headers: { Authorization: `Bearer ${idToken}` },
    });
    if (!response.ok) return { termsAccepted: false, assessmentCompleted: false };
    const payload = await response.json();
    return {
      termsAccepted: Boolean(payload.data?.terms_accepted),
      assessmentCompleted: Boolean(payload.data?.assessment_completed),
    };
  } catch {
    return { termsAccepted: false, assessmentCompleted: false };
  }
}

export default function VerifyPage() {
  const router = useRouter();
  const [codeId, setCodeId] = useState<string | null>(null);
  const [maskedEmail, setMaskedEmail] = useState<string>("");
  const [idToken, setIdToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isVerifying, setIsVerifying] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState(600); // 10 minutes
  const [resendCooldown, setResendCooldown] = useState(60);

  useEffect(() => {
    const storedCodeId = sessionStorage.getItem("verify_code_id");
    const storedEmail = sessionStorage.getItem("verify_email");
    const storedToken = sessionStorage.getItem("verify_id_token");
    if (!storedCodeId || !storedToken) {
      router.replace("/login");
      return;
    }
    setCodeId(storedCodeId);
    setMaskedEmail(storedEmail ?? "");
    setIdToken(storedToken);
  }, [router]);

  // Expiration countdown
  useEffect(() => {
    if (secondsLeft <= 0) return;
    const interval = setInterval(() => setSecondsLeft((s) => s - 1), 1000);
    return () => clearInterval(interval);
  }, [secondsLeft]);

  // Resend cooldown
  useEffect(() => {
    if (resendCooldown <= 0) return;
    const interval = setInterval(() => setResendCooldown((s) => s - 1), 1000);
    return () => clearInterval(interval);
  }, [resendCooldown]);

  const timerDisplay = useMemo(() => {
    const m = Math.floor(secondsLeft / 60);
    const s = secondsLeft % 60;
    return `${m}:${s.toString().padStart(2, "0")}`;
  }, [secondsLeft]);

  const isExpired = secondsLeft <= 0;

  const handleComplete = useCallback(
    async (code: string) => {
      if (!codeId || isVerifying) return;
      setError(null);
      setIsVerifying(true);

      try {
        const baseUrl = process.env.NEXT_PUBLIC_API_URL;
        const res = await fetch(`${baseUrl}/api/v1/auth/verify-code`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ code_id: codeId, code }),
        });

        const payload = await res.json();

        if (payload.data?.verified) {
          // Clean up session storage
          sessionStorage.removeItem("verify_code_id");
          sessionStorage.removeItem("verify_email");
          sessionStorage.removeItem("verify_id_token");

          // Complete login — set cookies from stored token
          if (idToken) {
            const { getAuth } = await import("firebase/auth");
            const auth = getAuth();
            const user = auth.currentUser;
            if (user) {
              const tokenResult = await user.getIdTokenResult();
              const role = (tokenResult.claims.role as AppRole | undefined) ?? null;
              const mustChangePassword = Boolean(tokenResult.claims.must_change_password);
              const subscription = (tokenResult.claims.subscription as string | undefined) ?? null;

              setCookie("auth_token", idToken);
              if (role) setCookie("user_role", role);
              else clearCookie("user_role");
              setCookie("must_change_password", mustChangePassword ? "true" : "false");
              setCookie("subscription_status", subscription ?? "none");

              if (mustChangePassword) {
                router.replace("/onboarding/password");
                return;
              }

              if (role === "trader" && subscription !== "active" && subscription) {
                router.replace("/renovacao");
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
              return;
            }
          }
          router.replace("/dashboard");
          return;
        }

        if (payload.data?.exhausted) {
          setCodeId(payload.data.new_code_id);
          sessionStorage.setItem("verify_code_id", payload.data.new_code_id);
          setError("Codigo invalidado. Novo codigo enviado para seu email.");
          setSecondsLeft(600);
          setResendCooldown(60);
          return;
        }

        setError(payload.error?.detail ?? "Codigo incorreto");
      } catch {
        setError("Erro ao verificar codigo. Tente novamente.");
      } finally {
        setIsVerifying(false);
      }
    },
    [codeId, idToken, isVerifying, router],
  );

  const handleResend = useCallback(
    async (method: "email" | "whatsapp" = "email") => {
      if (!codeId || resendCooldown > 0) return;
      setError(null);

      try {
        const baseUrl = process.env.NEXT_PUBLIC_API_URL;
        const res = await fetch(`${baseUrl}/api/v1/auth/resend-code`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ code_id: codeId, method }),
        });

        const payload = await res.json();
        if (payload.data?.code_sent) {
          setCodeId(payload.data.code_id);
          sessionStorage.setItem("verify_code_id", payload.data.code_id);
          setSecondsLeft(600);
          setResendCooldown(60);
          setError(null);
        } else {
          setError(payload.error?.detail ?? "Erro ao reenviar codigo");
        }
      } catch {
        setError("Erro ao reenviar codigo");
      }
    },
    [codeId, resendCooldown],
  );

  if (!codeId) return null;

  return (
    <main className="relative flex min-h-screen overflow-hidden">
      {/* Left panel */}
      <div className="relative hidden w-[55%] lg:block">
        <NetworkBackground />
        <div
          className="pointer-events-none absolute inset-0 z-[1] opacity-[0.03]"
          style={{
            backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")`,
          }}
        />
        <div
          className="pointer-events-none absolute inset-0 z-[2]"
          style={{ background: "radial-gradient(ellipse at center, transparent 30%, rgba(0,0,0,0.6) 100%)" }}
        />
        <div className="relative z-[3] flex h-full flex-col items-center justify-center p-10">
          <ShieldCheck className="size-16 text-signal-green/60" />
          <h2 className={cn("mt-6 text-[28px] text-white/80", syne.className)}>Verificacao em 2 etapas</h2>
          <p className="mt-3 max-w-sm text-center text-[14px] text-white/30">
            Para sua seguranca, enviamos um codigo de verificacao para seu email cadastrado.
          </p>
        </div>
      </div>

      {/* Right panel */}
      <div
        className="relative flex w-full flex-col items-center justify-center lg:w-[45%]"
        style={{ background: "linear-gradient(180deg, #0A0A0A 0%, #0D0D0D 50%, #0A0A0A 100%)" }}
      >
        <div className="absolute inset-y-0 left-0 hidden w-px bg-gradient-to-b from-transparent via-white/[0.06] to-transparent lg:block" />

        <div className="w-full max-w-[380px] px-6 animate-capital-reveal">
          <div className="mb-8 text-center">
            <div className="mx-auto mb-4 flex size-12 items-center justify-center rounded-xl border border-white/[0.06] bg-white/[0.03]">
              <Mail className="size-6 text-signal-green/70" />
            </div>
            <h1 className={cn("text-[22px] text-white", syne.className)}>Verificacao de seguranca</h1>
            <p className="mt-2 text-[13px] text-white/40">
              Enviamos um codigo de 5 digitos para <span className="text-white/60">{maskedEmail}</span>
            </p>
          </div>

          <VerificationCodeInput
            onComplete={handleComplete}
            disabled={isVerifying || isExpired}
            error={error}
          />

          {isVerifying && (
            <div className="mt-4 flex justify-center">
              <Loader2 className="size-5 animate-spin text-signal-green/60" />
            </div>
          )}

          <div className="mt-6 text-center">
            {!isExpired ? (
              <p className="text-[12px] text-white/30">
                Codigo expira em <span className="font-mono text-white/50">{timerDisplay}</span>
              </p>
            ) : (
              <p className="text-[12px] text-loss/70">Codigo expirado</p>
            )}
          </div>

          <div className="mt-4 flex flex-col items-center gap-2">
            <button
              onClick={() => handleResend("email")}
              disabled={resendCooldown > 0 && !isExpired}
              className={cn(
                "text-[13px] transition-colors",
                resendCooldown > 0 && !isExpired
                  ? "cursor-not-allowed text-white/20"
                  : "text-signal-green/60 hover:text-signal-green/80",
              )}
            >
              {resendCooldown > 0 && !isExpired ? `Reenviar em ${resendCooldown}s` : "Reenviar codigo por email"}
            </button>
            <button
              onClick={() => handleResend("whatsapp")}
              className="text-[12px] text-white/25 transition-colors hover:text-white/40"
            >
              Enviar por WhatsApp
            </button>
          </div>
        </div>
      </div>
    </main>
  );
}
