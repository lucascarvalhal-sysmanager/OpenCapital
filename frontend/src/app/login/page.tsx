"use client";

import { FirebaseError } from "firebase/app";
import { signInWithEmailAndPassword } from "firebase/auth";
import { Lock, Mail } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useMemo, useState } from "react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { auth } from "@/lib/firebase";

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
    <main className="min-h-screen bg-background">
      <div className="flex min-h-screen">
        <section className="relative hidden w-1/2 overflow-hidden lg:flex">
          <div
            className="absolute inset-0"
            style={{
              background: "linear-gradient(135deg, #145A3D 0%, #1C7C54 48%, #2A9D6E 100%)"
            }}
          />
          <div className="absolute -left-24 top-16 size-72 rounded-full bg-white/10 blur-3xl" />
          <div className="absolute -right-24 bottom-10 size-80 rounded-full bg-white/10 blur-3xl" />
          <div className="absolute left-1/2 top-1/2 size-[34rem] -translate-x-1/2 -translate-y-1/2 rounded-full bg-white/10 blur-3xl" />

          <div className="relative z-10 flex w-full flex-col items-center justify-center px-12 text-center">
            <div className="animate-capital-reveal">
              <OpenCapitalLogo
                className="inline-flex items-center gap-3"
                textClassName="text-hero tracking-tight text-white"
                markClassName="size-9 text-white"
              />
              <h1 className="mt-8 max-w-lg text-hero text-white">Bem-vindo de volta</h1>
              <p className="mt-4 max-w-md text-body-lg text-white/80">
                Continue acompanhando performance, operacoes e evolucao da sua carteira.
              </p>
            </div>

            <div className="stagger-children mt-16 grid grid-cols-3 gap-8 text-center">
              <div>
                <p className="font-mono text-display text-white">99.9%</p>
                <p className="text-data text-white/70">Uptime</p>
              </div>
              <div>
                <p className="font-mono text-display text-white">&lt;50ms</p>
                <p className="text-data text-white/70">Latencia</p>
              </div>
              <div>
                <p className="font-mono text-display text-white">24/7</p>
                <p className="text-data text-white/70">Operacao</p>
              </div>
            </div>
          </div>
        </section>

        <section className="flex w-full items-center justify-center px-6 py-8 lg:w-1/2 lg:px-10">
          <div className="w-full max-w-md animate-capital-reveal">
            <div className="mb-8 flex justify-center lg:hidden">
              <OpenCapitalLogo
                className="inline-flex items-center gap-2"
                markClassName="size-6 text-signal-green"
              />
            </div>

            <Card className="rounded-3xl border border-border bg-card p-1 shadow-xl">
              <CardHeader className="space-y-2 px-7 pt-7">
                <CardTitle className="text-display">Entrar</CardTitle>
                <CardDescription>Acesse sua conta de trader</CardDescription>
              </CardHeader>

              <CardContent className="px-7 pb-7">
                <form onSubmit={onSubmit} className="space-y-5">
                  <div className="space-y-2">
                    <label className="text-data font-semibold text-foreground" htmlFor="email">
                      Email
                    </label>
                    <div className="relative">
                      <Mail className="pointer-events-none absolute left-4 top-1/2 size-5 -translate-y-1/2 text-muted-foreground" />
                      <Input
                        id="email"
                        type="email"
                        value={email}
                        onChange={(event) => setEmail(event.target.value)}
                        autoComplete="email"
                        placeholder="seu@email.com"
                        className="h-12 rounded-xl border-2 border-border pl-12"
                        required
                      />
                    </div>
                  </div>

                  <div className="space-y-2">
                    <label className="text-data font-semibold text-foreground" htmlFor="password">
                      Senha
                    </label>
                    <div className="relative">
                      <Lock className="pointer-events-none absolute left-4 top-1/2 size-5 -translate-y-1/2 text-muted-foreground" />
                      <Input
                        id="password"
                        type="password"
                        value={password}
                        onChange={(event) => setPassword(event.target.value)}
                        autoComplete="current-password"
                        placeholder="••••••••"
                        className="h-12 rounded-xl border-2 border-border pl-12"
                        required
                      />
                    </div>
                  </div>

                  {error ? (
                    <p className="rounded-xl border border-loss/25 bg-loss/10 px-3 py-2 text-data text-loss">
                      {error}
                    </p>
                  ) : null}

                  <Button
                    type="submit"
                    disabled={isDisabled}
                    className="h-12 w-full rounded-xl text-base font-bold"
                  >
                    {isSubmitting ? "Entrando..." : "Entrar"}
                  </Button>
                </form>
              </CardContent>
            </Card>

            <p className="mt-6 text-center text-data text-muted-foreground">
              <Link className="transition-colors hover:text-foreground" href="/">
                ← Voltar para o site
              </Link>
            </p>
          </div>
        </section>
      </div>
    </main>
  );
}
