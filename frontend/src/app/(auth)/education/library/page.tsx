"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowLeft } from "lucide-react";

import { MaterialLibrary } from "@/components/education/MaterialLibrary";
import { MaterialPreviewDialog } from "@/components/education/MaterialPreviewDialog";
import { type EducationMaterial } from "@/components/education/MaterialCard";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiRequest } from "@/lib/api-client";

type RawEducationMaterial = {
  id?: string;
  title?: string;
  description?: string;
  category?: string;
  file_type?: string;
  file_size?: number;
  trader_level?: "iniciante" | "intermediario" | "avancado";
  is_available?: boolean;
};

type EducationLibraryPayload = {
  materials?: RawEducationMaterial[];
  updated_at?: string;
};

type SignedUrlPayload = {
  material_id?: string;
  download_url?: string;
  expires_at?: string;
  file_type?: string;
};

function normalizeMaterial(item: RawEducationMaterial): EducationMaterial {
  return {
    id: item.id ?? "",
    title: item.title ?? "Material sem titulo",
    description: item.description ?? "",
    category: item.category ?? "geral",
    fileType: item.file_type ?? "unknown",
    fileSize: item.file_size ?? 0,
    traderLevel: item.trader_level ?? "iniciante",
    isAvailable: Boolean(item.is_available),
  };
}

export default function EducationLibraryPage() {
  const [materials, setMaterials] = useState<EducationMaterial[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [loadingMaterialId, setLoadingMaterialId] = useState<string | null>(null);
  const [previewMaterial, setPreviewMaterial] = useState<EducationMaterial | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string>("");

  const loadLibrary = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await apiRequest<EducationLibraryPayload>("/api/v1/education/library");
      setMaterials((data.materials ?? []).map(normalizeMaterial));
    } catch (err) {
      setMaterials([]);
      setError(err instanceof Error ? err.message : "Falha ao carregar biblioteca");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadLibrary();
  }, [loadLibrary]);

  const requestSignedUrl = useCallback(async (materialId: string) => {
    return apiRequest<SignedUrlPayload>(`/api/v1/education/library/${materialId}/download-url`, {
      method: "POST",
    });
  }, []);

  const handleDownload = useCallback(
    async (item: EducationMaterial) => {
      setLoadingMaterialId(item.id);
      setError(null);

      try {
        const data = await requestSignedUrl(item.id);
        const url = data.download_url ?? "";
        if (!url) {
          throw new Error("Material indisponivel no momento");
        }
        if (typeof window !== "undefined") {
          window.open(url, "_blank", "noopener,noreferrer");
        }
      } catch {
        setError("Nao foi possivel baixar este material no momento.");
      } finally {
        setLoadingMaterialId(null);
      }
    },
    [requestSignedUrl]
  );

  const handlePreview = useCallback(
    async (item: EducationMaterial) => {
      setLoadingMaterialId(item.id);
      setError(null);

      try {
        const data = await requestSignedUrl(item.id);
        const url = data.download_url ?? "";
        if (!url) {
          throw new Error("Material indisponivel no momento");
        }
        setPreviewMaterial(item);
        setPreviewUrl(url);
      } catch {
        setError("Nao foi possivel carregar preview deste material.");
      } finally {
        setLoadingMaterialId(null);
      }
    },
    [requestSignedUrl]
  );

  const materialsCountLabel = useMemo(() => {
    if (isLoading) {
      return "Carregando...";
    }
    return `${materials.length} material(is)`;
  }, [isLoading, materials.length]);

  return (
    <main className="texture-dot-grid min-h-screen">
      <div className="mx-auto max-w-7xl space-y-6 p-6">
        <div>
          <Link
            href="/education/live"
            className="inline-flex items-center gap-1 text-sm text-muted-foreground transition-colors hover:text-foreground"
          >
            <ArrowLeft className="size-4" /> Voltar para aulas ao vivo
          </Link>
        </div>

        <section className="space-y-4">
          <div className="space-y-2">
            <h1 className="text-2xl font-bold tracking-tight">Biblioteca de Materiais</h1>
            <p className="text-sm text-muted-foreground">
              PDFs e planilhas para estudo offline, filtrados pelo seu nivel.
            </p>
            <div className="flex flex-wrap gap-2">
              <Link href="/education/live" className={buttonVariants({ variant: "outline", size: "sm" })}>
                Aulas ao vivo
              </Link>
              <Link href="/education/videos" className={buttonVariants({ variant: "outline", size: "sm" })}>
                Gravacoes
              </Link>
              <Link href="/education/library" className={buttonVariants({ size: "sm" })}>
                Biblioteca
              </Link>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Materiais disponiveis</CardTitle>
              <p className="text-xs text-muted-foreground">{materialsCountLabel}</p>
            </CardHeader>
            <CardContent>
              <MaterialLibrary
                materials={materials}
                isLoading={isLoading}
                error={error}
                loadingMaterialId={loadingMaterialId}
                onDownload={handleDownload}
                onPreview={handlePreview}
                onRetry={loadLibrary}
              />
            </CardContent>
          </Card>

          <MaterialPreviewDialog
            open={Boolean(previewMaterial)}
            title={previewMaterial?.title ?? "Material"}
            fileType={previewMaterial?.fileType ?? "unknown"}
            previewUrl={previewUrl}
            onOpenChange={(open) => {
              if (!open) {
                setPreviewMaterial(null);
                setPreviewUrl("");
              }
            }}
          />
        </section>
      </div>
    </main>
  );
}
