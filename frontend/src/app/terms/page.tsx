"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { acceptTerms } from "@/lib/auth";
import { Button } from "@/components/ui/button";

export default function TermsPage() {
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [acceptedPrivacy, setAcceptedPrivacy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const router = useRouter();

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!acceptedTerms || !acceptedPrivacy) {
      setError("Voce precisa aceitar os termos e a politica de privacidade.");
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await acceptTerms(acceptedTerms, acceptedPrivacy);
      router.push("/");
    } catch (err) {
      const message = err instanceof Error ? err.message : "Falha ao registrar aceite";
      setError(message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="mx-auto mt-10 max-w-3xl rounded-lg border border-border bg-card p-6">
      <h1 className="text-2xl font-semibold">Aceite de Termos</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        Leia e aceite os termos de uso e a politica de privacidade para continuar.
      </p>

      <section className="mt-6 space-y-4 text-sm">
        <article>
          <h2 className="font-medium">Termos de Uso</h2>
          <p className="mt-1 text-muted-foreground">
            Este conteudo possui risco de investimento. Decisoes financeiras sao de responsabilidade do trader.
          </p>
        </article>
        <article>
          <h2 className="font-medium">Politica de Privacidade (LGPD)</h2>
          <p className="mt-1 text-muted-foreground">
            Coletamos dados de uso e operacoes para personalizacao de experiencia e obrigacoes legais de auditoria.
          </p>
        </article>
      </section>

      <form className="mt-6 space-y-4" onSubmit={onSubmit}>
        <div>
          <label htmlFor="accept-terms" className="flex items-start gap-2 text-sm">
            <input
              id="accept-terms"
              type="checkbox"
              checked={acceptedTerms}
              onChange={(event) => setAcceptedTerms(event.target.checked)}
              aria-describedby={error ? "terms-error" : undefined}
            />
            <span>Li e aceito os Termos de Uso.</span>
          </label>
        </div>
        <div>
          <label htmlFor="accept-privacy" className="flex items-start gap-2 text-sm">
            <input
              id="accept-privacy"
              type="checkbox"
              checked={acceptedPrivacy}
              onChange={(event) => setAcceptedPrivacy(event.target.checked)}
              aria-describedby={error ? "terms-error" : undefined}
            />
            <span>Li e consinto com a Politica de Privacidade (LGPD).</span>
          </label>
        </div>
        {error ? (
          <p id="terms-error" role="alert" className="text-sm text-destructive">
            {error}
          </p>
        ) : null}
        <Button type="submit" disabled={submitting}>
          {submitting ? "Salvando..." : "Aceitar e continuar"}
        </Button>
      </form>
    </main>
  );
}
