import { MaterialCard, type EducationMaterial } from "./MaterialCard";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

type MaterialLibraryProps = {
  materials: EducationMaterial[];
  isLoading: boolean;
  error: string | null;
  loadingMaterialId: string | null;
  onDownload: (item: EducationMaterial) => void;
  onPreview: (item: EducationMaterial) => void;
  onRetry: () => void;
};

function MaterialLibrarySkeleton() {
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      <Skeleton className="h-48 w-full" />
      <Skeleton className="h-48 w-full" />
      <Skeleton className="h-48 w-full" />
    </div>
  );
}

export function MaterialLibrary({
  materials,
  isLoading,
  error,
  loadingMaterialId,
  onDownload,
  onPreview,
  onRetry,
}: MaterialLibraryProps) {
  if (isLoading) {
    return <MaterialLibrarySkeleton />;
  }

  if (error) {
    return (
      <section className="space-y-3">
        <p className="text-data text-muted-foreground">{error}</p>
        <Button onClick={onRetry}>Tentar novamente</Button>
      </section>
    );
  }

  if (materials.length === 0) {
    return <p className="text-data text-muted-foreground">Nenhum material disponivel para seu nivel no momento.</p>;
  }

  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {materials.map((item) => (
        <MaterialCard
          key={item.id}
          item={item}
          isLoading={loadingMaterialId === item.id}
          onDownload={onDownload}
          onPreview={onPreview}
        />
      ))}
    </div>
  );
}
