"use client";

import { ArrowLeft, CheckCircle2, Loader2, XCircle } from "lucide-react";
import { Syne } from "next/font/google";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { FormEvent, Suspense, useCallback, useEffect, useState } from "react";

import { NetworkBackground } from "@/components/login/network-background";
import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { cn } from "@/lib/utils";

const syne = Syne({
  subsets: ["latin"],
  display: "swap",
  weight: ["600", "700", "800"],
});

function ResetPasswordForm() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token") || "";

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isValidating, setIsValidating] = useState(true);
  const [tokenValid, setTokenValid] = useState<boolean | null>(null);
  const [tokenReason, setTokenReason] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [focused, setFocused] = useState<"password" | "confirm" | null>(null);

  const baseUrl = process.env.NEXT_PUBLIC_API_URL;

  const validateToken = useCallback(async () => {
    if (!token || !baseUrl) {
      setTokenValid(false);
      setTokenReason("not_found");
      setIsValidating(false);
      return;
    }

    try {
      const resp = await fetch(`${baseUrl}/api/v1/auth/validate-reset-token`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token }),
      });
      const body = await resp.json();
      const data = body.data || body;
      setTokenValid(data.valid === true);
      if (!data.valid) setTokenReason(data.reason || "invalid");
    } catch {
      setTokenValid(false);
      setTokenReason("error");
    } finally {
      setIsValidating(false);
    }
  }, [token, baseUrl]);

  useEffect(() => {
    void validateToken();
  }, [validateToken]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (newPassword !== confirmPassword) {
      setError("As senhas nao coincidem.");
      return;
    }

    if (newPassword.length < 8) {
      setError("A senha deve ter no minimo 8 caracteres.");
      return;
    }

    setIsSubmitting(true);

    try {
      const resp = await fetch(`${baseUrl}/api/v1/auth/reset-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, new_password: newPassword }),
      });

      if (!resp.ok) {
        const body = await resp.json().catch(() => ({}));
        throw new Error(body?.error?.detail || "Falha ao redefinir senha.");
      }

      setSuccess(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro inesperado.");
    } finally {
      setIsSubmitting(false);
    }
  }

  const reasonLabel: Record<string, string> = {
    expired: "Este link de reset expirou.",
    used: "Este link de reset ja foi utilizado.",
    not_found: "Link de reset invalido.",
    error: "Erro ao validar link.",
  };

  return (
    <main className="relative min-h-screen overflow-hidden">
      <NetworkBackground />

      <div
        className="pointer-events-none fixed inset-0 z-0 opacity-[0.03]"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")`,
          backgroundRepeat: "repeat",
        }}
      />

      <div
        className="pointer-events-none fixed inset-0 z-0"
        style={{
          background: "radial-gradient(ellipse at center, transparent 40%, rgba(0,0,0,0.5) 100%)",
        }}
      />

      <div className="relative z-10 flex min-h-screen flex-col items-center justify-center px-5 py-10">
        <div className="mb-10 text-center animate-capital-reveal">
          <OpenCapitalLogo
            className="inline-flex items-center gap-3"
            textClassName={cn("text-[28px] sm:text-[36px] tracking-[-0.03em] text-white", syne.className)}
            markClassName="size-7 sm:size-9 text-signal-green"
          />
        </div>

        <div className="w-full max-w-[400px] animate-capital-reveal" style={{ animationDelay: "200ms" }}>
          <div
            className="relative rounded-2xl border border-white/[0.06] p-8 sm:p-10"
            style={{
              background: "rgba(15, 15, 15, 0.7)",
              backdropFilter: "blur(40px) saturate(1.2)",
              boxShadow:
                "0 0 0 1px rgba(28, 124, 84, 0.05), 0 25px 60px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.03)",
            }}
          >
            <div className="absolute -top-px left-1/2 h-[2px] w-16 -translate-x-1/2 rounded-full bg-gradient-to-r from-transparent via-signal-green/60 to-transparent" />

            {isValidating ? (
              <div className="flex flex-col items-center gap-4 py-8">
                <Loader2 className="size-8 animate-spin text-signal-green" />
                <p className="text-[13px] text-white/40">Validando link...</p>
              </div>
            ) : tokenValid === false ? (
              <div className="text-center space-y-4 animate-capital-reveal">
                <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-loss/10">
                  <XCircle className="size-6 text-loss" />
                </div>
                <h1 className={cn("text-[22px] text-white", syne.className)}>
                  Link invalido
                </h1>
                <p className="text-[13px] text-white/40 leading-relaxed">
                  {reasonLabel[tokenReason || ""] || "Este link de reset nao e valido."}
                </p>
                <Link
                  href="/forgot-password"
                  className="inline-flex items-center gap-2 text-[13px] text-signal-green hover:text-mint-glow transition-colors"
                >
                  Solicitar novo link
                </Link>
              </div>
            ) : success ? (
              <div className="text-center space-y-4 animate-capital-reveal">
                <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-signal-green/10">
                  <CheckCircle2 className="size-6 text-signal-green" />
                </div>
                <h1 className={cn("text-[22px] text-white", syne.className)}>
                  Senha atualizada
                </h1>
                <p className="text-[13px] text-white/40 leading-relaxed">
                  Sua senha foi redefinida com sucesso. Voce ja pode fazer login.
                </p>
                <Link
                  href="/login"
                  className="inline-flex items-center gap-2 text-[13px] text-signal-green hover:text-mint-glow transition-colors"
                >
                  Ir para o login
                </Link>
              </div>
            ) : (
              <>
                <h1 className={cn("mb-1 text-[22px] text-white", syne.className)}>
                  Nova senha
                </h1>
                <p className="mb-8 text-[13px] text-white/30">
                  Defina sua nova senha para acessar a plataforma
                </p>

                <form onSubmit={onSubmit} className="space-y-5">
                  <div className="space-y-2">
                    <label
                      className="block text-[11px] font-medium uppercase tracking-[0.1em] text-white/40"
                      htmlFor="new-password"
                    >
                      Nova senha
                    </label>
                    <input
                      id="new-password"
                      type="password"
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      onFocus={() => setFocused("password")}
                      onBlur={() => setFocused(null)}
                      autoComplete="new-password"
                      placeholder="Minimo 8 caracteres"
                      required
                      minLength={8}
                      className={cn(
                        "h-12 w-full rounded-xl bg-white/[0.04] px-4 text-[14px] text-white placeholder:text-white/15 outline-none transition-all duration-300",
                        "border",
                        focused === "password"
                          ? "border-signal-green/40 shadow-[0_0_0_3px_rgba(28,124,84,0.08)]"
                          : "border-white/[0.06] hover:border-white/[0.1]",
                      )}
                    />
                  </div>

                  <div className="space-y-2">
                    <label
                      className="block text-[11px] font-medium uppercase tracking-[0.1em] text-white/40"
                      htmlFor="confirm-password"
                    >
                      Confirmar senha
                    </label>
                    <input
                      id="confirm-password"
                      type="password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      onFocus={() => setFocused("confirm")}
                      onBlur={() => setFocused(null)}
                      autoComplete="new-password"
                      placeholder="Repita a nova senha"
                      required
                      minLength={8}
                      className={cn(
                        "h-12 w-full rounded-xl bg-white/[0.04] px-4 text-[14px] text-white placeholder:text-white/15 outline-none transition-all duration-300",
                        "border",
                        focused === "confirm"
                          ? "border-signal-green/40 shadow-[0_0_0_3px_rgba(28,124,84,0.08)]"
                          : "border-white/[0.06] hover:border-white/[0.1]",
                      )}
                    />
                  </div>

                  {error && (
                    <div className="rounded-lg border border-loss/20 bg-loss/5 px-4 py-3 text-[13px] text-loss/90 animate-capital-reveal">
                      {error}
                    </div>
                  )}

                  <button
                    type="submit"
                    disabled={isSubmitting || !newPassword || !confirmPassword}
                    className={cn(
                      "group relative flex h-12 w-full items-center justify-center gap-2 rounded-xl text-[14px] font-semibold transition-all duration-300",
                      "outline-none focus-visible:ring-2 focus-visible:ring-signal-green/50 focus-visible:ring-offset-2 focus-visible:ring-offset-[#0A0A0A]",
                      isSubmitting || !newPassword || !confirmPassword
                        ? "cursor-not-allowed bg-white/[0.04] text-white/20"
                        : "bg-signal-green text-white shadow-[0_4px_20px_rgba(28,124,84,0.3)] hover:bg-mint-glow hover:shadow-[0_4px_24px_rgba(42,157,110,0.35)] active:scale-[0.98]",
                    )}
                  >
                    {isSubmitting ? (
                      <Loader2 className="size-5 animate-spin" />
                    ) : (
                      "Redefinir senha"
                    )}
                  </button>

                  <div className="text-center">
                    <Link
                      href="/login"
                      className="inline-flex items-center gap-2 text-[13px] text-white/30 hover:text-white/50 transition-colors"
                    >
                      <ArrowLeft className="size-3.5" />
                      Voltar ao login
                    </Link>
                  </div>
                </form>
              </>
            )}
          </div>
        </div>
      </div>
    </main>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-black">
          <Loader2 className="size-8 animate-spin text-signal-green" />
        </div>
      }
    >
      <ResetPasswordForm />
    </Suspense>
  );
}
