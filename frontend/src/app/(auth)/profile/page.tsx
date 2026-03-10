"use client";

import {
  Award,
  BarChart3,
  BookOpen,
  Calendar,
  Clock,
  Crosshair,
  LineChart,
  Mail,
  RefreshCw,
  Shield,
  Sparkles,
  Target,
  TrendingUp,
  User,
} from "lucide-react";
import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useProfile } from "@/hooks/use-profile";
import { useAuthStore } from "@/stores/auth-store";
import {
  formatAssessmentDate,
  formatExperienceYears,
  formatInvestmentMode,
  formatInvestmentProfile,
  formatMarketKnowledge,
  formatRiskTolerance,
  getTraderLevelConfig,
} from "@/lib/profile";
import { cn } from "@/lib/utils";

/* ─── Assessment Field Row ─── */

function ProfileField({
  icon: Icon,
  label,
  value,
}: {
  icon: typeof User;
  label: string;
  value: string;
}) {
  return (
    <div className="flex items-center gap-3 border-b border-border/30 py-3 last:border-0 last:pb-0 first:pt-0">
      <div className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary/8">
        <Icon className="size-3.5 text-primary/70" />
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-[11px] uppercase tracking-wider text-muted-foreground/60">{label}</p>
        <p className="text-data font-medium text-foreground">{value}</p>
      </div>
    </div>
  );
}

/* ─── Loading Skeleton ─── */

function ProfileSkeleton() {
  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-6 sm:px-6">
      <Skeleton className="h-36 w-full rounded-2xl" />
      <div className="grid gap-4 sm:grid-cols-2">
        <Skeleton className="h-64 w-full rounded-xl" />
        <Skeleton className="h-64 w-full rounded-xl" />
      </div>
    </div>
  );
}

/* ─── Page ─── */

export default function ProfilePage() {
  const email = useAuthStore((s) => s.email);
  const role = useAuthStore((s) => s.role);
  const { data: profile, isLoading, error } = useProfile();

  if (isLoading) {
    return (
      <main className="texture-dot-grid min-h-screen">
        <ProfileSkeleton />
      </main>
    );
  }

  if (error) {
    return (
      <main className="texture-dot-grid min-h-screen">
        <div className="mx-auto max-w-3xl px-4 py-12 text-center sm:px-6">
          <p className="text-data text-muted-foreground">{error}</p>
        </div>
      </main>
    );
  }

  const displayName = profile?.userName ?? email?.split("@")[0] ?? "Trader";
  const levelConfig = getTraderLevelConfig(profile?.traderLevel ?? null);

  return (
    <main className="texture-dot-grid min-h-screen">
      <div className="mx-auto max-w-3xl space-y-6 px-4 py-6 sm:px-6">
        {/* ═══ HERO ═══ */}
        <header className="animate-capital-reveal relative overflow-hidden rounded-2xl border border-border/40 bg-card">
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-br from-primary/[0.04] via-transparent to-transparent" />
          <div className="pointer-events-none absolute inset-0 texture-scanlines opacity-50" />

          <div className="relative flex flex-col items-center gap-4 p-6 sm:flex-row sm:gap-6 sm:p-8">
            {/* Avatar */}
            <div className="relative">
              <div className="absolute -inset-1 rounded-full bg-gradient-to-br from-emerald-deep to-mint-glow opacity-30 blur-sm" />
              <div className="relative flex size-20 items-center justify-center rounded-full border border-primary/30 bg-gradient-to-br from-emerald-deep/80 to-signal-green text-h2 font-bold text-capital-white">
                {displayName.charAt(0).toUpperCase()}
              </div>
            </div>

            {/* Info */}
            <div className="min-w-0 flex-1 text-center sm:text-left">
              <h1 className="text-h3 font-semibold tracking-tight text-foreground capitalize">
                {displayName}
              </h1>
              <p className="mt-0.5 text-data text-muted-foreground">{email}</p>

              <div className="mt-3 flex flex-wrap items-center justify-center gap-2 sm:justify-start">
                {/* Level badge */}
                {profile?.assessmentCompleted && profile.traderLevel && (
                  <Badge
                    variant="outline"
                    className={cn(
                      "gap-1.5 text-[11px] uppercase tracking-wider",
                      levelConfig.color,
                      levelConfig.border,
                      levelConfig.bg,
                    )}
                  >
                    <Award className="size-3" />
                    {levelConfig.label}
                  </Badge>
                )}

                {/* Role badge */}
                {role && (
                  <Badge
                    variant="outline"
                    className="gap-1 border-border/40 text-[11px] uppercase tracking-wider text-muted-foreground"
                  >
                    <Shield className="size-3" />
                    {role}
                  </Badge>
                )}
              </div>
            </div>
          </div>
        </header>

        {/* ═══ ASSESSMENT NOT COMPLETED ═══ */}
        {!profile?.assessmentCompleted && (
          <Card className="animate-capital-reveal border-dashed border-caution/30" style={{ animationDelay: "100ms" }}>
            <CardContent className="flex flex-col items-center gap-4 py-8 text-center">
              <div className="flex size-12 items-center justify-center rounded-xl bg-caution/10">
                <Sparkles className="size-5 text-caution" />
              </div>
              <div>
                <p className="text-base font-semibold text-foreground">Assessment pendente</p>
                <p className="mt-1 text-data text-muted-foreground">
                  Complete o assessment para desbloquear conteudo personalizado ao seu nivel.
                </p>
              </div>
              <Link
                href="/onboarding/assessment"
                className="rounded-lg bg-primary px-5 py-2 text-data font-medium text-primary-foreground transition-colors hover:bg-primary/90"
              >
                Completar assessment
              </Link>
            </CardContent>
          </Card>
        )}

        {/* ═══ ASSESSMENT DATA ═══ */}
        {profile?.assessmentCompleted && (
          <div className="stagger-children grid gap-4 sm:grid-cols-2">
            {/* Perfil de Investimento */}
            <Card className="border-border/40">
              <CardHeader>
                <div className="flex items-center gap-2">
                  <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
                    <BarChart3 className="size-3.5 text-primary" />
                  </div>
                  <CardTitle className="text-data">Perfil de Investimento</CardTitle>
                </div>
              </CardHeader>
              <CardContent>
                <ProfileField
                  icon={TrendingUp}
                  label="Perfil"
                  value={formatInvestmentProfile(profile.investmentProfile)}
                />
                <ProfileField
                  icon={Clock}
                  label="Modo de Investimento"
                  value={formatInvestmentMode(profile.investmentMode)}
                />
                <ProfileField
                  icon={Calendar}
                  label="Experiencia"
                  value={formatExperienceYears(profile.experienceYears)}
                />
              </CardContent>
            </Card>

            {/* Conhecimento & Risco */}
            <Card className="border-border/40">
              <CardHeader>
                <div className="flex items-center gap-2">
                  <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
                    <Target className="size-3.5 text-primary" />
                  </div>
                  <CardTitle className="text-data">Conhecimento & Risco</CardTitle>
                </div>
              </CardHeader>
              <CardContent>
                <ProfileField
                  icon={Crosshair}
                  label="Tolerancia a Risco"
                  value={formatRiskTolerance(profile.riskToleranceLevel)}
                />
                <ProfileField
                  icon={BookOpen}
                  label="Conhecimento de Mercado"
                  value={formatMarketKnowledge(profile.marketKnowledge)}
                />
                <ProfileField
                  icon={LineChart}
                  label="Nivel de Educacao"
                  value={profile.educationProfileLevel
                    ? profile.educationProfileLevel.charAt(0).toUpperCase() + profile.educationProfileLevel.slice(1)
                    : "—"
                  }
                />
              </CardContent>
            </Card>
          </div>
        )}

        {/* ═══ ACCOUNT INFO ═══ */}
        <Card className="animate-capital-reveal border-border/40" style={{ animationDelay: "200ms" }}>
          <CardHeader>
            <div className="flex items-center gap-2">
              <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
                <User className="size-3.5 text-primary" />
              </div>
              <CardTitle className="text-data">Conta</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            <ProfileField
              icon={Mail}
              label="Email"
              value={email ?? "—"}
            />
            <ProfileField
              icon={Shield}
              label="Plano"
              value={role === "trader" ? "Pro" : role ? role.charAt(0).toUpperCase() + role.slice(1) : "—"}
            />
            {profile?.assessmentCompleted && (
              <ProfileField
                icon={Calendar}
                label="Assessment concluido em"
                value={formatAssessmentDate(profile.assessmentCompletedAt)}
              />
            )}
          </CardContent>
        </Card>

        {/* ═══ REFAZER ASSESSMENT ═══ */}
        {profile?.assessmentCompleted && (
          <div className="animate-capital-reveal flex justify-center" style={{ animationDelay: "250ms" }}>
            <Link
              href="/onboarding/assessment?redo"
              className="group flex items-center gap-2 rounded-lg border border-border/30 px-4 py-2.5 text-[13px] font-medium text-muted-foreground/60 transition-all hover:border-border-hover hover:text-foreground"
            >
              <RefreshCw className="size-3.5 transition-transform group-hover:rotate-45" />
              Refazer assessment
            </Link>
          </div>
        )}

        {/* ═══ FOOTER ═══ */}
        <footer className="flex items-center justify-center py-4">
          <span className="font-mono text-[11px] uppercase tracking-[0.2em] text-muted-foreground/30">
            OpenCapital Profile
          </span>
        </footer>
      </div>
    </main>
  );
}
