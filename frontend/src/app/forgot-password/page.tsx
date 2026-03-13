"use client";

import { ArrowLeft, Loader2, Mail } from "lucide-react";
import { Syne } from "next/font/google";
import Link from "next/link";
import { FormEvent, useState } from "react";

import { NetworkBackground } from "@/components/login/network-background";
import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { cn } from "@/lib/utils";

const syne = Syne({
  subsets: ["latin"],
  display: "swap",
  weight: ["600", "700", "800"],
});

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [focused, setFocused] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const baseUrl = process.env.NEXT_PUBLIC_API_URL;
      if (!baseUrl) throw new Error("API nao configurada");

      const resp = await fetch(`${baseUrl}/api/v1/auth/forgot-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });

      if (!resp.ok) {
        const body = await resp.json().catch(() => ({}));
        throw new Error(body?.error?.detail || "Falha ao solicitar reset.");
      }

      setSent(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro inesperado.");
    } finally {
      setIsSubmitting(false);
    }
  }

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

            {sent ? (
              <div className="text-center space-y-4 animate-capital-reveal">
                <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-signal-green/10">
                  <Mail className="size-6 text-signal-green" />
                </div>
                <h1 className={cn("text-[22px] text-white", syne.className)}>
                  Verifique seu email
                </h1>
                <p className="text-[13px] text-white/40 leading-relaxed">
                  Se o email estiver cadastrado, voce recebera um link para redefinir sua senha.
                </p>
                <Link
                  href="/login"
                  className="inline-flex items-center gap-2 text-[13px] text-signal-green hover:text-mint-glow transition-colors"
                >
                  <ArrowLeft className="size-3.5" />
                  Voltar ao login
                </Link>
              </div>
            ) : (
              <>
                <h1 className={cn("mb-1 text-[22px] text-white", syne.className)}>
                  Esqueceu a senha?
                </h1>
                <p className="mb-8 text-[13px] text-white/30">
                  Informe seu email para receber o link de reset
                </p>

                <form onSubmit={onSubmit} className="space-y-5">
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
                      onFocus={() => setFocused(true)}
                      onBlur={() => setFocused(false)}
                      autoComplete="email"
                      placeholder="seu@email.com"
                      required
                      className={cn(
                        "h-12 w-full rounded-xl bg-white/[0.04] px-4 text-[14px] text-white placeholder:text-white/15 outline-none transition-all duration-300",
                        "border",
                        focused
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
                    disabled={isSubmitting || !email}
                    className={cn(
                      "group relative flex h-12 w-full items-center justify-center gap-2 rounded-xl text-[14px] font-semibold transition-all duration-300",
                      "outline-none focus-visible:ring-2 focus-visible:ring-signal-green/50 focus-visible:ring-offset-2 focus-visible:ring-offset-[#0A0A0A]",
                      isSubmitting || !email
                        ? "cursor-not-allowed bg-white/[0.04] text-white/20"
                        : "bg-signal-green text-white shadow-[0_4px_20px_rgba(28,124,84,0.3)] hover:bg-mint-glow hover:shadow-[0_4px_24px_rgba(42,157,110,0.35)] active:scale-[0.98]",
                    )}
                  >
                    {isSubmitting ? (
                      <Loader2 className="size-5 animate-spin" />
                    ) : (
                      "Enviar link de reset"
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
