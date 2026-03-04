import { TraderProgressCard } from "@/components/trader-progress-card";

export function GamificationSidebar() {
  return (
    <aside className="space-y-4" aria-label="Gamification Sidebar">
      <TraderProgressCard compact />
      <div className="rounded-lg border border-border bg-card p-4">
        <h2 className="text-lg font-semibold">Missoes</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          Em breve: missoes diarias e desafios semanais.
        </p>
      </div>
    </aside>
  );
}
