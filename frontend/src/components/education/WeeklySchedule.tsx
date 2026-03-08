import { LiveClassCard, type LiveClass } from "./LiveClassCard";
import { Button } from "../ui/button";
import { Skeleton } from "../ui/skeleton";

function ScheduleSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-6 w-48" />
      <Skeleton className="h-40 w-full" />
      <Skeleton className="h-40 w-full" />
    </div>
  );
}

type WeeklyScheduleProps = {
  classes: LiveClass[];
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
};

export function WeeklySchedule({ classes, isLoading, error, onRetry }: WeeklyScheduleProps) {
  if (isLoading) {
    return <ScheduleSkeleton />;
  }

  if (error) {
    return (
      <section>
        <div className="space-y-1">
          <h2 className="text-base font-semibold">Grade da Semana</h2>
          <p className="text-data text-muted-foreground">Falha ao carregar aulas ao vivo.</p>
        </div>
        <div className="mt-3 space-y-3">
          <p className="text-data text-muted-foreground">{error}</p>
          <Button onClick={onRetry}>Tentar novamente</Button>
        </div>
      </section>
    );
  }

  if (classes.length === 0) {
    return (
      <section>
        <div className="space-y-1">
          <h2 className="text-base font-semibold">Grade da Semana</h2>
          <p className="text-data text-muted-foreground">
            Aulas ao vivo organizadas em formato de timeline semanal.
          </p>
        </div>
        <div className="mt-3">
          <p className="text-data text-muted-foreground">Nenhuma aula programada para esta semana</p>
        </div>
      </section>
    );
  }

  const sortedClasses = [...classes].sort((a, b) => a.scheduledAt.localeCompare(b.scheduledAt));

  return (
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
      {sortedClasses.map((item) => (
        <LiveClassCard key={item.id} item={item} />
      ))}
    </div>
  );
}
