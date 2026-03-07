import { Badge } from "../ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";
import { Skeleton } from "../ui/skeleton";
import { formatDateTime } from "../../lib/dashboard";
import { cn } from "../../lib/utils";

type DataUpdateStatusProps = {
  lastDataUpdateAt: string | null;
  staleData: boolean;
  staleThresholdHours: number;
  isLoading?: boolean;
  error?: string | null;
};

function DataUpdateStatusSkeleton() {
  return (
    <Card>
      <CardHeader>
        <Skeleton className="h-6 w-48" />
        <Skeleton className="h-4 w-72" />
      </CardHeader>
      <CardContent>
        <Skeleton className="h-6 w-56" />
      </CardContent>
    </Card>
  );
}

export function DataUpdateStatus({
  lastDataUpdateAt,
  staleData,
  staleThresholdHours,
  isLoading = false,
  error = null
}: DataUpdateStatusProps) {
  if (isLoading) {
    return <DataUpdateStatusSkeleton />;
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Status de Atualizacao</CardTitle>
          <CardDescription>Falha ao carregar o status.</CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">{error}</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Status de Atualizacao</CardTitle>
        <CardDescription>Acompanhe quando os dados operacionais foram atualizados.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {lastDataUpdateAt ? (
          <p className="text-sm text-muted-foreground">
            Ultima atualizacao: {formatDateTime(lastDataUpdateAt)}
          </p>
        ) : (
          <p className="text-sm text-muted-foreground">Sem atualizacao registrada</p>
        )}

        <Badge
          variant="outline"
          className={cn(staleData ? "border-caution text-caution" : "border-profit text-profit")}
        >
          {staleData
            ? `Dados sem atualizacao ha mais de ${staleThresholdHours}h`
            : "Dados atualizados"}
        </Badge>
      </CardContent>
    </Card>
  );
}
