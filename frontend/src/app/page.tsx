import { Skeleton } from "@/components/ui/skeleton";

export default function Home() {
  return (
    <div className="container mx-auto px-6 py-8">
      <h1 className="mb-6 text-3xl font-bold">Dashboard</h1>
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3" role="article">
        <div className="rounded-lg border border-border bg-card p-6">
          <h2 className="mb-2 text-lg font-semibold text-card-foreground">
            Carteira
          </h2>
          <Skeleton className="h-20 w-full" />
        </div>
        <div className="rounded-lg border border-border bg-card p-6">
          <h2 className="mb-2 text-lg font-semibold text-card-foreground">
            Performance
          </h2>
          <Skeleton className="h-20 w-full" />
        </div>
        <div className="rounded-lg border border-border bg-card p-6">
          <h2 className="mb-2 text-lg font-semibold text-card-foreground">
            Agentes IA
          </h2>
          <Skeleton className="h-20 w-full" />
        </div>
      </div>
    </div>
  );
}
