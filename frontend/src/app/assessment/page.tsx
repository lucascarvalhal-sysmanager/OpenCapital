"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { submitAssessment } from "@/lib/auth";
import { Button } from "@/components/ui/button";

export default function AssessmentPage() {
  const [experienceYears, setExperienceYears] = useState(0);
  const [marketKnowledge, setMarketKnowledge] = useState(3);
  const [riskTolerance, setRiskTolerance] = useState(3);
  const [resultLevel, setResultLevel] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const router = useRouter();
  const redirectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    return () => {
      if (redirectTimeoutRef.current) {
        clearTimeout(redirectTimeoutRef.current);
      }
    };
  }, []);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const result = await submitAssessment(experienceYears, marketKnowledge, riskTolerance);
      setResultLevel(result.level);
      redirectTimeoutRef.current = setTimeout(() => {
        router.push("/");
      }, 1200);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Falha ao enviar assessment";
      setError(message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="mx-auto mt-10 max-w-2xl rounded-lg border border-border bg-card p-6">
      <h1 className="text-2xl font-semibold">Assessment Inicial</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        Responda para configurarmos seu ambiente inicial.
      </p>

      <form className="mt-6 space-y-4" onSubmit={onSubmit}>
        <div>
          <label htmlFor="experience-years" className="mb-1 block text-sm">
            Anos de experiencia em trading
          </label>
          <input
            id="experience-years"
            type="number"
            min={0}
            max={50}
            value={experienceYears}
            onChange={(event) => setExperienceYears(Number(event.target.value))}
            className="w-full rounded border border-border bg-background px-3 py-2"
            aria-describedby={error ? "assessment-error" : undefined}
          />
        </div>
        <div>
          <label htmlFor="market-knowledge" className="mb-1 block text-sm">
            Conhecimento de mercado (1-5)
          </label>
          <input
            id="market-knowledge"
            type="number"
            min={1}
            max={5}
            value={marketKnowledge}
            onChange={(event) => setMarketKnowledge(Number(event.target.value))}
            className="w-full rounded border border-border bg-background px-3 py-2"
            aria-describedby={error ? "assessment-error" : undefined}
          />
        </div>
        <div>
          <label htmlFor="risk-tolerance" className="mb-1 block text-sm">
            Tolerancia a risco (1-5)
          </label>
          <input
            id="risk-tolerance"
            type="number"
            min={1}
            max={5}
            value={riskTolerance}
            onChange={(event) => setRiskTolerance(Number(event.target.value))}
            className="w-full rounded border border-border bg-background px-3 py-2"
            aria-describedby={error ? "assessment-error" : undefined}
          />
        </div>
        {error ? (
          <p id="assessment-error" role="alert" className="text-sm text-destructive">
            {error}
          </p>
        ) : null}
        {resultLevel ? (
          <p role="status" className="text-sm text-muted-foreground">
            Nivel identificado: {resultLevel}. Redirecionando para o dashboard...
          </p>
        ) : null}
        <Button type="submit" disabled={submitting}>
          {submitting ? "Processando..." : "Finalizar assessment"}
        </Button>
      </form>
    </main>
  );
}
