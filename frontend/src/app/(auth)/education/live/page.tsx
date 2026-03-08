"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowLeft, Clock3, FileSpreadsheet, FileText, PlayCircle } from "lucide-react";

import { LiveClassCard } from "@/components/education/LiveClassCard";
import { WeeklySchedule } from "@/components/education/WeeklySchedule";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiRequest } from "@/lib/api-client";
import type { LiveClass } from "@/components/education/LiveClassCard";

type RawLiveClass = {
  id?: string;
  title?: string;
  professor?: string;
  category?: string;
  zoom_link?: string;
  session_type?: "ao-vivo" | "gravada";
  scheduled_at?: string;
  duration_minutes?: number;
};

type LiveClassesPayload = {
  week_start?: string;
  week_end?: string;
  classes?: RawLiveClass[];
};

const MOCK_WEEKLY_CLASSES: LiveClass[] = [
  {
    id: "mock-1",
    title: "Analise Tecnica Avancada",
    professor: "Ricardo Almeida",
    category: "trading",
    zoomLink: "https://zoom.us/j/mock-1",
    sessionType: "ao-vivo",
    scheduledAt: "2026-03-09T19:00:00+00:00",
    durationMinutes: 90,
  },
  {
    id: "mock-2",
    title: "Macroeconomia & Cenarios",
    professor: "Ana Beatriz",
    category: "macro",
    zoomLink: "https://zoom.us/j/mock-2",
    sessionType: "gravada",
    scheduledAt: "2026-03-11T19:00:00+00:00",
    durationMinutes: 60,
  },
  {
    id: "mock-3",
    title: "Fundamentos de Renda Fixa",
    professor: "Marina Costa",
    category: "renda fixa",
    zoomLink: "https://zoom.us/j/mock-3",
    sessionType: "ao-vivo",
    scheduledAt: "2026-03-12T19:00:00+00:00",
    durationMinutes: 60,
  },
  {
    id: "mock-4",
    title: "Valuation de Empresas",
    professor: "Eduardo Santos",
    category: "analise",
    zoomLink: "https://zoom.us/j/mock-4",
    sessionType: "gravada",
    scheduledAt: "2026-03-13T19:00:00+00:00",
    durationMinutes: 90,
  }
];

function normalizeClasses(items: RawLiveClass[] | undefined): LiveClass[] {
  return (items ?? []).map((item) => ({
    id: item.id ?? "",
    title: item.title ?? "",
    professor: item.professor ?? "",
    category: item.category ?? "",
    zoomLink: item.zoom_link ?? "",
    sessionType: item.session_type ?? "ao-vivo",
    scheduledAt: item.scheduled_at ?? "",
    durationMinutes: item.duration_minutes ?? 60
  }));
}

function formatWeekRange(start: string | null, end: string | null): string {
  if (!start || !end) {
    return "Semana atual";
  }
  const startDate = new Date(start);
  const endDate = new Date(end);
  if (Number.isNaN(startDate.getTime()) || Number.isNaN(endDate.getTime())) {
    return "Semana atual";
  }
  return `${startDate.toLocaleDateString("pt-BR")} - ${endDate.toLocaleDateString("pt-BR")}`;
}

export default function LiveEducationPage() {
  const [classes, setClasses] = useState<LiveClass[]>([]);
  const [weekStart, setWeekStart] = useState<string | null>(null);
  const [weekEnd, setWeekEnd] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchClasses = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const payload = await apiRequest<LiveClassesPayload>("/api/v1/education/live");
      setClasses(normalizeClasses(payload.classes));
      setWeekStart(payload.week_start ?? null);
      setWeekEnd(payload.week_end ?? null);
    } catch (err) {
      setClasses([]);
      setWeekStart(null);
      setWeekEnd(null);
      setError(err instanceof Error ? err.message : "Falha ao carregar aulas ao vivo");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchClasses();
  }, [fetchClasses]);

  const weekRange = useMemo(() => formatWeekRange(weekStart, weekEnd), [weekStart, weekEnd]);
  const shouldUseMock = !isLoading && !error && classes.length === 0;
  const displayClasses = shouldUseMock ? MOCK_WEEKLY_CLASSES : classes;
  const featuredClass = useMemo(
    () => displayClasses.find((item) => item.sessionType === "ao-vivo") ?? displayClasses[0] ?? null,
    [displayClasses]
  );

  const libraryItems = [
    { title: "Modelo Mental: Gestao de Risco", type: "PDF" as const },
    { title: "Guia Completo de Renda Fixa", type: "PDF" as const },
    { title: "Planilha de Controle de Carteira", type: "EXCEL" as const },
    { title: "Framework de Analise Fundamentalista", type: "PDF" as const },
    { title: "Resumo: Aula de Valuation", type: "PDF" as const }
  ];

  return (
    <main className="texture-dot-grid min-h-screen">
      <div className="mx-auto max-w-7xl space-y-6 p-6">
        <div>
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-1 text-data text-muted-foreground transition-colors hover:text-foreground"
          >
            <ArrowLeft className="size-4" /> Voltar
          </Link>
        </div>

        <section className="space-y-4">
          <div className="space-y-3">
            <h1 className="text-h1 tracking-tight">Educacao ao Vivo</h1>
            <div className="flex flex-wrap gap-2">
              <Link href="/education/live" className={buttonVariants({ size: "sm" })}>
                Aulas ao vivo
              </Link>
              <Link href="/education/videos" className={buttonVariants({ variant: "outline", size: "sm" })}>
                Gravacoes
              </Link>
              <Link href="/education/library" className={buttonVariants({ variant: "outline", size: "sm" })}>
                Biblioteca
              </Link>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-[2fr_1fr]">
            <section className="space-y-6">
              <div className="overflow-hidden rounded-xl border border-border/70 bg-gradient-to-br from-[#0f1226] to-[#0a0c18] p-6 text-primary-foreground">
                <div className="space-y-4">
                  <div className="flex items-center gap-2">
                    <Badge className="bg-red-500 text-white hover:bg-red-500">
                      {featuredClass?.sessionType === "ao-vivo" ? "AO VIVO AGORA" : "GRAVADA"}
                    </Badge>
                    <Badge variant="outline" className="border-white/20 text-white/80">
                      {featuredClass?.category ?? "TRADING"}
                    </Badge>
                  </div>

                  <div className="space-y-2">
                    <h2 className="text-display tracking-tight">
                      {featuredClass?.title ?? "Analise Tecnica Avancada"}
                    </h2>
                    <p className="text-data text-white/75">
                      Prof. {featuredClass?.professor ?? "Ricardo Almeida"} • {weekRange}
                    </p>
                    <p className="max-w-2xl text-data text-white/70">
                      Padroes graficos, suportes, resistencias e indicadores para operacoes de curto
                      prazo.
                    </p>
                  </div>

                  {featuredClass ? (
                    <div className="flex flex-wrap items-center gap-3">
                      <a
                        href={featuredClass.zoomLink ?? "#"}
                        target="_blank"
                        rel="noopener noreferrer"
                        className={`${buttonVariants({ variant: "default" })} bg-white text-black hover:bg-white/90`}
                      >
                        <PlayCircle className="size-4" /> Entrar na Sala
                      </a>
                      <span className="inline-flex items-center gap-1 text-data text-white/70">
                        <Clock3 className="size-4" /> {featuredClass.durationMinutes} min
                      </span>
                    </div>
                  ) : null}
                </div>
              </div>

              <Card>
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-base">Grade da Semana</CardTitle>
                    <span className="text-mono-sm font-mono text-muted-foreground">{weekRange}</span>
                  </div>
                </CardHeader>
                <CardContent>
                  <WeeklySchedule
                    classes={displayClasses}
                    isLoading={isLoading}
                    error={error}
                    onRetry={fetchClasses}
                  />
                </CardContent>
              </Card>
            </section>

            <aside className="space-y-3 rounded-xl border border-border/60 bg-card/30 p-4">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold">Biblioteca</h2>
                <span className="text-caption text-muted-foreground">Ver tudo</span>
              </div>
              {libraryItems.map((item) => (
                <div key={item.title} className="flex items-start gap-3 rounded-lg border border-border/60 px-3 py-2.5">
                  <span
                    className={`mt-0.5 inline-flex size-7 items-center justify-center rounded-md ${
                      item.type === "EXCEL"
                        ? "bg-emerald-500/15 text-emerald-500"
                        : "bg-rose-500/15 text-rose-500"
                    }`}
                  >
                    {item.type === "EXCEL" ? (
                      <FileSpreadsheet className="size-4" />
                    ) : (
                      <FileText className="size-4" />
                    )}
                  </span>
                  <div>
                    <p className="text-data font-medium text-foreground">{item.title}</p>
                    <p className="text-caption text-muted-foreground">{item.type}</p>
                  </div>
                </div>
              ))}
            </aside>
          </div>
        </section>

        <section className="rounded-xl border border-info/20 bg-info/10 px-4 py-3">
          <p className="text-data text-foreground/80">
            Grade da semana com aulas ao vivo via Zoom. Periodo atual:{" "}
            <span className="font-mono">{weekRange}</span>
          </p>
          {shouldUseMock ? (
            <p className="mt-1 text-caption text-info">
              Exibindo grade mock para demonstracao visual.
            </p>
          ) : null}
        </section>
      </div>
    </main>
  );
}
