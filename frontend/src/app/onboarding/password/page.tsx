"use client";

import { FirebaseError } from "firebase/app";
import { updatePassword } from "firebase/auth";
import { Lock } from "lucide-react";
import { useRouter } from "next/navigation";
import { FormEvent, useMemo, useState } from "react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { auth } from "@/lib/firebase";

function normalizeError(error: unknown): string {
  if (error instanceof FirebaseError) {
    return error.message;
  }
  return "Nao foi possivel atualizar a senha.";
}

export default function PasswordOnboardingPage() {
  const router = useRouter();
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isDisabled = useMemo(
    () => isSubmitting || !newPassword || newPassword.length < 8 || newPassword !== confirmPassword,
    [confirmPassword, isSubmitting, newPassword]
  );

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (!auth) {
      setError("Firebase nao configurado no frontend.");
      router.replace("/login");
      return;
    }

    if (!auth.currentUser) {
      setError("Sessao expirada. Faca login novamente.");
      router.replace("/login");
      return;
    }

    setIsSubmitting(true);
    try {
      await updatePassword(auth.currentUser, newPassword);
      document.cookie = "must_change_password=false; Path=/; SameSite=Lax";
      router.replace("/dashboard");
    } catch (submitError) {
      setError(normalizeError(submitError));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4 py-12">
      <div className="w-full max-w-md animate-capital-reveal">
        <div className="mb-8 flex justify-center">
          <OpenCapitalLogo
            className="inline-flex items-center gap-2"
            textClassName="text-lg font-semibold tracking-tight text-foreground"
            markClassName="size-6 text-signal-green"
          />
        </div>

        <Card className="border border-border">
          <CardHeader className="space-y-2 text-center">
            <div className="mx-auto flex size-12 items-center justify-center rounded-xl bg-primary/10">
              <Lock className="size-6 text-primary" />
            </div>
            <CardTitle className="text-xl font-bold">Troca de senha obrigatoria</CardTitle>
            <CardDescription>Defina uma nova senha para continuar.</CardDescription>
          </CardHeader>

          <CardContent>
            <form onSubmit={onSubmit} className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-semibold text-foreground" htmlFor="new-password">
                  Nova senha
                </label>
                <Input
                  id="new-password"
                  type="password"
                  value={newPassword}
                  onChange={(event) => setNewPassword(event.target.value)}
                  autoComplete="new-password"
                  placeholder="Minimo 8 caracteres"
                  className="h-12 rounded-xl border-2 border-border"
                  required
                  minLength={8}
                />
              </div>

              <div className="space-y-2">
                <label className="text-sm font-semibold text-foreground" htmlFor="confirm-password">
                  Confirmar nova senha
                </label>
                <Input
                  id="confirm-password"
                  type="password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  autoComplete="new-password"
                  placeholder="Repita a senha"
                  className="h-12 rounded-xl border-2 border-border"
                  required
                />
              </div>

              {newPassword && confirmPassword && newPassword !== confirmPassword ? (
                <p className="text-sm text-caution">As senhas nao coincidem.</p>
              ) : null}

              {error ? (
                <p className="rounded-xl border border-loss/25 bg-loss/10 px-3 py-2 text-sm text-loss">
                  {error}
                </p>
              ) : null}

              <Button
                type="submit"
                disabled={isDisabled}
                className="w-full"
                size="lg"
              >
                {isSubmitting ? "Salvando..." : "Salvar senha"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}
