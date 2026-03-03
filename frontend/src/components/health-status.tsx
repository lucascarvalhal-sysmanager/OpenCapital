"use client";

import { useHealth } from "@/hooks/use-health";
import { Skeleton } from "@/components/ui/skeleton";

export function HealthStatus() {
  const { data, isLoading, isError } = useHealth();

  if (isLoading) return <Skeleton className="h-6 w-32" />;
  if (isError) return <span className="text-destructive text-sm" role="status">API offline</span>;

  const status = data?.data?.status ?? "unknown";
  const color = status === "healthy" ? "text-green-500" : "text-yellow-500";

  return (
    <span className={`text-sm font-medium ${color}`} role="status">
      {status === "healthy" ? "Sistemas OK" : "Degradado"}
    </span>
  );
}
