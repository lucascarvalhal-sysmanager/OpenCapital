"use client";

import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";

import {
  buildAssessmentPayload,
  getPostConsentRedirectPath,
  isAssessmentStepActionDisabled,
  type AssessmentAnswers,
} from "../../../lib/onboarding";
import { apiRequest } from "../../../lib/api-client";

type AssessmentStep = {
  key: keyof AssessmentAnswers;
  title: string;
  options: Array<{ value: AssessmentAnswers[keyof AssessmentAnswers]; label: string }>;
};

type AssessmentResponse = {
  trader_level: "iniciante" | "intermediario" | "avancado";
  assessment_completed: boolean;
  next_step?: string;
};

const steps: AssessmentStep[] = [
  {
    key: "experienceLevel",
    title: "Qual seu nivel de experiencia com trading?",
    options: [
      { value: "experiencia_zero", label: "Estou comecando agora" },
      { value: "alguma_experiencia", label: "Ja operei algumas vezes" },
      { value: "experiente", label: "Opero com frequencia" },
    ],
  },
  {
    key: "financialKnowledge",
    title: "Como voce classifica seu conhecimento financeiro?",
    options: [
      { value: "baixo", label: "Basico" },
      { value: "medio", label: "Intermediario" },
      { value: "alto", label: "Avancado" },
    ],
  },
  {
    key: "riskTolerance",
    title: "Qual seu apetite a risco?",
    options: [
      { value: "conservador", label: "Conservador" },
      { value: "moderado", label: "Moderado" },
      { value: "agressivo", label: "Agressivo" },
    ],
  },
];

function setCookie(name: string, value: string): void {
  document.cookie = `${name}=${encodeURIComponent(value)}; Path=/; SameSite=Lax`;
}

export default function AssessmentOnboardingPage() {
  const router = useRouter();
  const [currentStep, setCurrentStep] = useState(0);
  const [answers, setAnswers] = useState<Partial<AssessmentAnswers>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const step = steps[currentStep];
  const selected = (answers[step.key] as string | undefined) ?? null;
  const isLastStep = currentStep === steps.length - 1;

  const progressLabel = useMemo(() => `Passo ${currentStep + 1}/${steps.length}`, [currentStep]);

  async function submitAssessment() {
    if (!answers.experienceLevel || !answers.financialKnowledge || !answers.riskTolerance) {
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const data = await apiRequest<AssessmentResponse>("/api/v1/users/me/assessment", {
        method: "POST",
        body: buildAssessmentPayload({
          experienceLevel: answers.experienceLevel,
          financialKnowledge: answers.financialKnowledge,
          riskTolerance: answers.riskTolerance,
        }),
      });

      setCookie("assessment_completed", data.assessment_completed ? "true" : "false");
      router.replace(data.next_step ?? getPostConsentRedirectPath({ assessmentCompleted: true }));
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Nao foi possivel concluir o assessment.");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handlePrimaryAction() {
    if (isAssessmentStepActionDisabled(selected, isSubmitting)) {
      return;
    }

    if (!isLastStep) {
      setCurrentStep((value) => value + 1);
      return;
    }

    await submitAssessment();
  }

  return (
    <main style={{ maxWidth: 720, margin: "2rem auto", padding: "1rem", lineHeight: 1.5 }}>
      <h1>Assessment de Perfil</h1>
      <p>{progressLabel}</p>
      <p>{step.title}</p>

      <section style={{ display: "grid", gap: "0.75rem", marginTop: "1rem" }}>
        {step.options.map((option) => {
          const active = selected === option.value;
          return (
            <button
              key={option.value}
              type="button"
              onClick={() => setAnswers((prev) => ({ ...prev, [step.key]: option.value }))}
              style={{
                textAlign: "left",
                border: active ? "2px solid #111" : "1px solid #d4d4d8",
                background: active ? "#f5f5f5" : "#fff",
                borderRadius: "10px",
                padding: "0.85rem 1rem",
                cursor: "pointer",
              }}
              aria-pressed={active}
            >
              {option.label}
            </button>
          );
        })}
      </section>

      {error ? <p style={{ color: "crimson", marginTop: "0.75rem" }}>{error}</p> : null}

      <div style={{ display: "flex", gap: "0.75rem", marginTop: "1rem" }}>
        <button
          type="button"
          onClick={() => setCurrentStep((value) => Math.max(0, value - 1))}
          disabled={currentStep === 0 || isSubmitting}
        >
          Voltar
        </button>
        <button type="button" onClick={handlePrimaryAction} disabled={isAssessmentStepActionDisabled(selected, isSubmitting)}>
          {isSubmitting ? "Enviando..." : isLastStep ? "Concluir assessment" : "Proximo"}
        </button>
      </div>
    </main>
  );
}
