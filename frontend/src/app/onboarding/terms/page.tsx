"use client";

import { ShieldCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { apiRequest } from "@/lib/api-client";
import { getPostConsentRedirectPath, isTermsSubmitDisabled } from "@/lib/onboarding";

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
    <main className="flex min-h-screen items-center justify-center bg-background px-4 py-12">
      <div className="w-full max-w-lg animate-capital-reveal">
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
              <ShieldCheck className="size-6 text-primary" />
            </div>
            <CardTitle className="text-xl font-bold">Termos de Uso e Disclaimer de Risco</CardTitle>
            <CardDescription>
              Leia atentamente antes de prosseguir.
            </CardDescription>
          </CardHeader>

          <CardContent>
            <div className="mb-6 space-y-3 rounded-xl border border-border bg-muted/50 p-4 text-sm text-muted-foreground">
              <p>
                Este produto oferece conteudo educacional e suporte a decisao. Operacoes em renda variavel envolvem risco de
                perda parcial ou total do capital.
              </p>
              <p>
                Ao confirmar, voce declara que leu os termos de uso, compreendeu os riscos financeiros e concede consentimento
                LGPD para tratamento dos dados estritamente necessarios a execucao do servico.
              </p>
            </div>

            <form onSubmit={onSubmit} className="space-y-4">
              <label
                htmlFor="terms-accept"
                className="flex cursor-pointer items-start gap-3 rounded-xl border border-border p-4 transition-colors hover:bg-muted/50"
              >
                <input
                  id="terms-accept"
                  type="checkbox"
                  checked={accepted}
                  onChange={(event) => setAccepted(event.target.checked)}
                  className="mt-0.5 size-4 accent-primary"
                />
                <span className="text-sm text-foreground">
                  Li e aceito os Termos de Uso, Disclaimer de Risco e o consentimento LGPD.
                </span>
              </label>

              {error ? (
                <p className="rounded-xl border border-loss/25 bg-loss/10 px-3 py-2 text-sm text-loss">
                  {error}
                </p>
              ) : null}

              <Button
                type="submit"
                disabled={isTermsSubmitDisabled(accepted, isSubmitting)}
                className="w-full"
                size="lg"
              >
                {isSubmitting ? "Confirmando..." : "Confirmar aceite"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}
