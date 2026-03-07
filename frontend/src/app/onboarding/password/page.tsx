"use client";

import { FirebaseError } from "firebase/app";
import { updatePassword } from "firebase/auth";
import { useRouter } from "next/navigation";
import { FormEvent, useMemo, useState } from "react";

import { auth } from "../../../lib/firebase";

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
      setError("Sessao expirada. Faça login novamente.");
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
    <main style={{ maxWidth: 460, margin: "3rem auto", padding: "1rem" }}>
      <h1>Troca de senha obrigatoria</h1>
      <p>Defina uma nova senha para continuar.</p>

      <form onSubmit={onSubmit} style={{ display: "grid", gap: "0.75rem" }}>
        <label htmlFor="new-password">Nova senha</label>
        <input
          id="new-password"
          type="password"
          value={newPassword}
          onChange={(event) => setNewPassword(event.target.value)}
          autoComplete="new-password"
          required
          minLength={8}
        />

        <label htmlFor="confirm-password">Confirmar nova senha</label>
        <input
          id="confirm-password"
          type="password"
          value={confirmPassword}
          onChange={(event) => setConfirmPassword(event.target.value)}
          autoComplete="new-password"
          required
        />

        {error ? <p style={{ color: "crimson" }}>{error}</p> : null}

        <button type="submit" disabled={isDisabled}>
          {isSubmitting ? "Salvando..." : "Salvar senha"}
        </button>
      </form>
    </main>
  );
}
