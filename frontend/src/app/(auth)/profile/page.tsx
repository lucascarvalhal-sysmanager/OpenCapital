"use client";

import {
  AlertTriangle,
  Award,
  BarChart3,
  BookOpen,
  Calendar,
  Clock,
  Crosshair,
  Download,
  LineChart,
  Loader2,
  Lock,
  Mail,
  RefreshCw,
  Shield,
  ShieldOff,
  Sparkles,
  Target,
  Trash2,
  TrendingUp,
  User,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { DeviceListSection } from "@/components/profile/device-list-section";
import { useProfile } from "@/hooks/use-profile";
import { apiRequest } from "@/lib/api-client";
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

/* ─── Privacy Section (LGPD) ─── */

function PrivacySection({
  profile,
  onUpdate,
}: {
  profile: ReturnType<typeof import("@/lib/profile").normalizeProfile> | null;
  onUpdate: () => void;
}) {
  const router = useRouter();
  const [exporting, setExporting] = useState(false);
  const [revoking, setRevoking] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const consentDate = profile?.lgpdConsentAt
    ? new Date(profile.lgpdConsentAt).toLocaleDateString("pt-BR", {
        day: "2-digit",
        month: "long",
        year: "numeric",
      })
    : null;

  async function handleExport() {
    setExporting(true);
    setActionError(null);
    try {
      const data = await apiRequest<Record<string, unknown>>("/api/v1/users/me/data-export");
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `meus-dados-opencapital-${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      setActionError("Falha ao exportar dados. Tente novamente.");
    } finally {
      setExporting(false);
    }
  }

  async function handleRevokeConsent() {
    setRevoking(true);
    setActionError(null);
    try {
      await apiRequest("/api/v1/users/me/revoke-consent", { method: "POST" });
      onUpdate();
    } catch {
      setActionError("Falha ao revogar consentimento. Tente novamente.");
    } finally {
      setRevoking(false);
    }
  }

  async function handleDeleteData() {
    setDeleting(true);
    setActionError(null);
    try {
      await apiRequest("/api/v1/users/me/data-deletion", { method: "POST" });
      document.cookie = "auth_token=; Path=/; Max-Age=0; SameSite=Lax";
      document.cookie = "user_role=; Path=/; Max-Age=0; SameSite=Lax";
      router.replace("/login");
    } catch {
      setActionError("Falha ao solicitar exclusão. Tente novamente.");
      setDeleting(false);
    }
  }

  return (
    <Card className="animate-capital-reveal border-border/40" style={{ animationDelay: "300ms" }}>
      <CardHeader>
        <div className="flex items-center gap-2">
          <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
            <Lock className="size-3.5 text-primary" />
          </div>
          <CardTitle className="text-data">Privacidade e Dados</CardTitle>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Consent status */}
        <div className="flex items-center gap-3 border-b border-border/30 pb-3">
          <div className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary/8">
            <Shield className="size-3.5 text-primary/70" />
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-[11px] uppercase tracking-wider text-muted-foreground/60">
              Consentimento LGPD
            </p>
            <p className="text-data font-medium text-foreground">
              {profile?.lgpdConsent ? `Aceito em ${consentDate ?? "—"}` : "Nao concedido"}
            </p>
            {profile?.lgpdConsentVersion && (
              <p className="text-[11px] text-muted-foreground/40">
                Versão: {profile.lgpdConsentVersion}
              </p>
            )}
          </div>
        </div>

        {actionError && (
          <p className="rounded-lg border border-loss/20 bg-loss/5 px-3 py-2 text-[12px] text-loss/90">
            {actionError}
          </p>
        )}

        {/* Action buttons */}
        <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
          {/* Export */}
          <Button
            variant="outline"
            size="sm"
            onClick={handleExport}
            disabled={exporting}
            className="gap-1.5"
          >
            {exporting ? <Loader2 className="size-3.5 animate-spin" /> : <Download className="size-3.5" />}
            Exportar meus dados
          </Button>

          {/* Revoke consent */}
          {profile?.lgpdConsent && (
            <Button
              variant="outline"
              size="sm"
              onClick={handleRevokeConsent}
              disabled={revoking}
              className="gap-1.5 text-caution hover:text-caution"
            >
              {revoking ? <Loader2 className="size-3.5 animate-spin" /> : <ShieldOff className="size-3.5" />}
              Revogar consentimento
            </Button>
          )}

          {/* Delete data */}
          {!confirmDelete ? (
            <Button
              variant="outline"
              size="sm"
              onClick={() => setConfirmDelete(true)}
              className="gap-1.5 text-loss hover:text-loss"
            >
              <Trash2 className="size-3.5" />
              Solicitar exclusão dos meus dados
            </Button>
          ) : (
            <div className="w-full rounded-lg border border-loss/30 bg-loss/5 p-4">
              <div className="mb-3 flex items-start gap-2">
                <AlertTriangle className="mt-0.5 size-4 shrink-0 text-loss" />
                <div className="text-[13px] text-foreground/80">
                  <p className="font-semibold">Tem certeza?</p>
                  <ul className="mt-1 list-disc space-y-0.5 pl-4 text-[12px] text-muted-foreground">
                    <li>Sua conta será desativada imediatamente</li>
                    <li>Seus dados serão excluídos após 30 dias</li>
                    <li>Esta ação é irreversível após o prazo</li>
                  </ul>
                </div>
              </div>
              <div className="flex gap-2">
                <Button
                  variant="destructive"
                  size="sm"
                  onClick={handleDeleteData}
                  disabled={deleting}
                  className="gap-1.5"
                >
                  {deleting ? <Loader2 className="size-3.5 animate-spin" /> : <Trash2 className="size-3.5" />}
                  Confirmar exclusão
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setConfirmDelete(false)}
                >
                  Cancelar
                </Button>
              </div>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

/* ─── Page ─── */

export default function ProfilePage() {
  const email = useAuthStore((s) => s.email);
  const role = useAuthStore((s) => s.role);
  const { data: profile, isLoading, error, reload } = useProfile();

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

        {/* ═══ DISPOSITIVOS ═══ */}
        <DeviceListSection />

        {/* ═══ PRIVACIDADE & DADOS (LGPD) ═══ */}
        <PrivacySection profile={profile} onUpdate={reload} />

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
