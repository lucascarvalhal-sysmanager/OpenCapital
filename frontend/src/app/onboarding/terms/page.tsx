"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { apiRequest } from "../../../lib/api-client";
import { getPostConsentRedirectPath, isTermsSubmitDisabled } from "../../../lib/onboarding";

type TermsConsentResponse = {
  terms_accepted: boolean;
  terms_accepted_at: string;
  assessment_completed: boolean;
  next_step?: string;
};

const TERMS_VERSION = "2026-03-07";
const LGPD_CONSENT_VERSION = "2026-03-07";
const CONSENT_SOURCE = "onboarding_terms_page";

function setCookie(name: string, value: string): void {
  document.cookie = `${name}=${encodeURIComponent(value)}; Path=/; SameSite=Lax`;
}

export default function TermsOnboardingPage() {
  const router = useRouter();
  const [accepted, setAccepted] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isTermsSubmitDisabled(accepted, isSubmitting)) {
      return;
    }

    setError(null);
    setIsSubmitting(true);

    try {
      const data = await apiRequest<TermsConsentResponse>("/api/v1/users/me/terms-consent", {
        method: "POST",
        body: {
          terms_accepted: true,
          lgpd_consent: true,
          terms_version: TERMS_VERSION,
          lgpd_consent_version: LGPD_CONSENT_VERSION,
          consent_source: CONSENT_SOURCE
        }
      });

      setCookie("terms_accepted", "true");
      setCookie("assessment_completed", data.assessment_completed ? "true" : "false");
      router.replace(data.next_step ?? getPostConsentRedirectPath({ assessmentCompleted: data.assessment_completed }));
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Nao foi possivel registrar o aceite.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main style={{ maxWidth: 760, margin: "2rem auto", padding: "1rem", lineHeight: 1.5 }}>
      <h1>Termos de Uso e Disclaimer de Risco</h1>
      <p>
        Este produto oferece conteudo educacional e suporte a decisao. Operacoes em renda variavel envolvem risco de
        perda parcial ou total do capital.
      </p>
      <p>
        Ao confirmar, voce declara que leu os termos de uso, compreendeu os riscos financeiros e concede consentimento
        LGPD para tratamento dos dados estritamente necessarios a execucao do servico.
      </p>

      <form onSubmit={onSubmit} style={{ display: "grid", gap: "0.75rem", marginTop: "1.25rem" }}>
        <label htmlFor="terms-accept" style={{ display: "flex", gap: "0.5rem", alignItems: "start" }}>
          <input
            id="terms-accept"
            type="checkbox"
            checked={accepted}
            onChange={(event) => setAccepted(event.target.checked)}
          />
          <span>Li e aceito os Termos de Uso, Disclaimer de Risco e o consentimento LGPD.</span>
        </label>

        {error ? <p style={{ color: "crimson" }}>{error}</p> : null}

        <button type="submit" disabled={isTermsSubmitDisabled(accepted, isSubmitting)}>
          {isSubmitting ? "Confirmando..." : "Confirmar aceite"}
        </button>
      </form>
    </main>
  );
}
