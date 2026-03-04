import Link from "next/link";

import { DashboardErrorBoundary } from "@/components/dashboard-error-boundary";
import { Skeleton } from "@/components/ui/skeleton";
import { HealthStatus } from "@/components/health-status";
import { Button } from "@/components/ui/button";
import { PerformanceDashboard } from "@/components/performance-dashboard";
import { TraderProgressCard } from "@/components/trader-progress-card";
import { GamificationSidebar } from "@/components/gamification-sidebar";

export default function Home() {
  return (
    <div className="container mx-auto px-6 py-8">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <div className="flex items-center gap-2">
          <Button asChild variant="outline" size="sm">
            <Link href="/trader/history">Historico</Link>
          </Button>
          <Button asChild variant="outline" size="sm">
            <Link href="/trader/agents">Agentes</Link>
          </Button>
          <Button asChild variant="outline" size="sm">
            <Link href="/trader/agents/live">Tempo Real</Link>
          </Button>
          <Button asChild variant="outline" size="sm">
            <Link href="/settings">Configuracoes</Link>
          </Button>
          <HealthStatus />
        </div>
      </div>
      <div className="grid gap-6 lg:grid-cols-[2fr_1fr]">
        <div className="grid gap-6 sm:grid-cols-2" role="article">
          <div className="rounded-lg border border-border bg-card p-6">
            <h2 className="mb-2 text-lg font-semibold text-card-foreground">
              Carteira
            </h2>
            <Skeleton className="h-20 w-full" />
          </div>
          <TraderProgressCard />
          <DashboardErrorBoundary>
            <PerformanceDashboard />
          </DashboardErrorBoundary>
          <div className="rounded-lg border border-border bg-card p-6">
            <h2 className="mb-2 text-lg font-semibold text-card-foreground">
              Agentes IA
            </h2>
            <Skeleton className="h-20 w-full" />
          </div>
        </div>
        <GamificationSidebar />
      </div>
    </div>
  );
}
