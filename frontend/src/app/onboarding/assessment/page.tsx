"use client";

import { Brain } from "lucide-react";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { apiRequest } from "@/lib/api-client";
import {
  buildAssessmentPayload,
  getPostConsentRedirectPath,
  isAssessmentStepActionDisabled,
  type AssessmentAnswers,
} from "@/lib/onboarding";
import { cn } from "@/lib/utils";

type AssessmentStep = {
  key: keyof AssessmentAnswers;
  title: string;
  options?: Array<{ value: AssessmentAnswers[keyof AssessmentAnswers]; label: string; description: string }>;
  inputPlaceholder?: string;
};

type AssessmentResponse = {
  trader_level: "iniciante" | "intermediario" | "avancado";
  assessment_completed: boolean;
  next_step?: string;
};

const steps: AssessmentStep[] = [
  {
    key: "userName",
    title: "Como voce gostaria de ser chamado?",
    inputPlaceholder: "Digite seu nome",
  },
  {
    key: "investmentProfile",
    title: "Qual seu perfil de investimento?",
    options: [
      { value: "preservacao", label: "Preservacao", description: "Foco em manter capital e volatilidade baixa" },
      { value: "equilibrado", label: "Equilibrado", description: "Busca equilibrio entre risco e retorno" },
      { value: "crescimento", label: "Crescimento", description: "Busca crescimento com maior tolerancia a risco" },
    ],
  },
  {
    key: "investmentMode",
    title: "Qual seu modo de investimento preferido?",
    options: [
      { value: "curto_prazo", label: "Curto prazo", description: "Operacoes rapidas e frequentes" },
      { value: "medio_prazo", label: "Medio prazo", description: "Posicoes por dias ou semanas" },
      { value: "longo_prazo", label: "Longo prazo", description: "Foco em horizonte de meses/anos" },
    ],
  },
  {
    key: "experienceYears",
    title: "Ha quanto tempo voce investe ou opera?",
    options: [
      { value: "0_1", label: "0 a 1 ano", description: "Estou no inicio da jornada" },
      { value: "2_5", label: "2 a 5 anos", description: "Tenho experiencia intermediaria" },
      { value: "6_plus", label: "6+ anos", description: "Tenho experiencia avancada" },
    ],
  },
  {
    key: "riskToleranceLevel",
    title: "Qual seu nivel de tolerancia a risco?",
    options: [
      { value: "baixo", label: "Baixo", description: "Prefiro menor volatilidade" },
      { value: "medio", label: "Medio", description: "Aceito oscilacoes moderadas" },
      { value: "alto", label: "Alto", description: "Aceito oscilacoes altas por retorno potencial" },
    ],
  },
  {
    key: "marketKnowledge",
    title: "Como voce avalia seu conhecimento de mercado?",
    options: [
      { value: "basico", label: "Basico", description: "Conheco o essencial" },
      { value: "intermediario", label: "Intermediario", description: "Entendo os principais conceitos" },
      { value: "avancado", label: "Avancado", description: "Domino estrategias e analises" },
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
  const selected = (answers[step.key] as string | undefined) ?? "";
  const isLastStep = currentStep === steps.length - 1;
  const progressPct = useMemo(() => ((currentStep + 1) / steps.length) * 100, [currentStep]);

  async function submitAssessment() {
    if (
      !answers.userName ||
      !answers.investmentProfile ||
      !answers.investmentMode ||
      !answers.experienceYears ||
      !answers.riskToleranceLevel ||
      !answers.marketKnowledge
    ) {
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const data = await apiRequest<AssessmentResponse>("/api/v1/users/me/assessment", {
        method: "POST",
        body: buildAssessmentPayload({
          userName: answers.userName,
          investmentProfile: answers.investmentProfile,
          investmentMode: answers.investmentMode,
          experienceYears: answers.experienceYears,
          riskToleranceLevel: answers.riskToleranceLevel,
          marketKnowledge: answers.marketKnowledge,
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
    if (isAssessmentStepActionDisabled(selected || null, isSubmitting)) {
      return;
    }

    if (!isLastStep) {
      setCurrentStep((value) => value + 1);
      return;
    }

    await submitAssessment();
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
          <CardHeader className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex size-10 items-center justify-center rounded-xl bg-primary/10">
                <Brain className="size-5 text-primary" />
              </div>
              <span className="text-sm font-medium text-muted-foreground">
                {currentStep + 1}/{steps.length}
              </span>
            </div>

            <div className="h-1 w-full overflow-hidden rounded-full bg-muted">
              <div
                className="h-full rounded-full bg-primary transition-all duration-300 ease-out"
                style={{ width: `${progressPct}%` }}
              />
            </div>

            <CardTitle className="text-lg font-bold">{step.title}</CardTitle>
            <CardDescription>
              {step.options ? "Selecione a opcao que melhor descreve voce." : "Preencha o campo para continuar."}
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-4">
            {step.options ? (
              <div className="stagger-children space-y-3">
                {step.options.map((option) => {
                  const active = selected === option.value;
                  return (
                    <button
                      key={option.value}
                      type="button"
                      onClick={() => setAnswers((prev) => ({ ...prev, [step.key]: option.value }))}
                      className={cn(
                        "w-full rounded-xl border p-4 text-left transition-all",
                        active
                          ? "border-primary bg-primary/10 shadow-glow"
                          : "border-border bg-card hover:border-border-hover hover:bg-muted/50"
                      )}
                      aria-pressed={active}
                    >
                      <p className="text-sm font-semibold text-foreground">{option.label}</p>
                      <p className="mt-0.5 text-sm text-muted-foreground">{option.description}</p>
                    </button>
                  );
                })}
              </div>
            ) : (
              <input
                type="text"
                value={selected}
                onChange={(event) => setAnswers((prev) => ({ ...prev, [step.key]: event.target.value }))}
                placeholder={step.inputPlaceholder}
                className="w-full rounded-xl border border-border bg-card px-4 py-3 text-sm text-foreground outline-none transition-all focus:border-primary"
              />
            )}

            {error ? (
              <p className="rounded-xl border border-loss/25 bg-loss/10 px-3 py-2 text-sm text-loss">
                {error}
              </p>
            ) : null}

            <div className="flex gap-3 pt-2">
              <Button
                type="button"
                variant="outline"
                onClick={() => setCurrentStep((value) => Math.max(0, value - 1))}
                disabled={currentStep === 0 || isSubmitting}
                className="flex-1"
              >
                Voltar
              </Button>
              <Button
                type="button"
                onClick={handlePrimaryAction}
                disabled={isAssessmentStepActionDisabled(selected || null, isSubmitting)}
                className="flex-1"
              >
                {isSubmitting ? "Enviando..." : isLastStep ? "Concluir" : "Proximo"}
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}
