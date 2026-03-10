"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { BookOpen, Loader2, Plus, Save, Trash2 } from "lucide-react";

import { AdminPageShell } from "@/components/admin/admin-page-shell";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { apiRequest } from "@/lib/api-client";

type TraderLevel = "iniciante" | "intermediario" | "avancado";

type AdminLiveClass = {
  id: string;
  title: string;
  professor: string;
  category: string;
  zoom_link: string;
  scheduled_at: string;
  duration_minutes: number;
  trader_level: TraderLevel;
  is_active: boolean;
};

type AdminVideo = {
  id: string;
  title: string;
  description: string;
  category: string;
  subject: string;
  panda_video_id: string;
  trader_level: TraderLevel;
  thumbnail_url?: string;
  is_active: boolean;
};

type AdminMaterial = {
  id: string;
  title: string;
  description: string;
  category: string;
  trader_level: TraderLevel;
  file_type: string;
  file_size: number;
  storage_path?: string;
  is_active: boolean;
};

const DEFAULT_LIVE: Omit<AdminLiveClass, "id"> = {
  title: "",
  professor: "",
  category: "",
  zoom_link: "",
  scheduled_at: "",
  duration_minutes: 60,
  trader_level: "iniciante",
  is_active: true,
};

const DEFAULT_VIDEO: Omit<AdminVideo, "id"> = {
  title: "",
  description: "",
  category: "",
  subject: "",
  panda_video_id: "",
  trader_level: "iniciante",
  thumbnail_url: "",
  is_active: true,
};

const DEFAULT_MATERIAL_META = {
  title: "",
  description: "",
  category: "",
  trader_level: "iniciante" as TraderLevel,
  is_active: true,
};

async function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const value = String(reader.result || "");
      const base64 = value.includes(",") ? value.split(",")[1] : value;
      resolve(base64);
    };
    reader.onerror = () => reject(new Error("Falha ao ler arquivo"));
    reader.readAsDataURL(file);
  });
}

function levelOptions() {
  return (
    <>
      <option value="iniciante">Iniciante</option>
      <option value="intermediario">Intermediario</option>
      <option value="avancado">Avancado</option>
    </>
  );
}

export default function AdminEducationPage() {
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [liveClasses, setLiveClasses] = useState<AdminLiveClass[]>([]);
  const [videos, setVideos] = useState<AdminVideo[]>([]);
  const [materials, setMaterials] = useState<AdminMaterial[]>([]);

  const [editingLiveId, setEditingLiveId] = useState<string | null>(null);
  const [editingVideoId, setEditingVideoId] = useState<string | null>(null);
  const [editingMaterialId, setEditingMaterialId] = useState<string | null>(null);

  const [liveForm, setLiveForm] = useState(DEFAULT_LIVE);
  const [videoForm, setVideoForm] = useState(DEFAULT_VIDEO);
  const [materialMeta, setMaterialMeta] = useState(DEFAULT_MATERIAL_META);
  const [materialFile, setMaterialFile] = useState<File | null>(null);

  const loadData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [liveResp, videosResp, materialsResp] = await Promise.all([
        apiRequest<{ classes: AdminLiveClass[] }>("/api/v1/admin/education/live"),
        apiRequest<{ videos: AdminVideo[] }>("/api/v1/admin/education/videos"),
        apiRequest<{ materials: AdminMaterial[] }>("/api/v1/admin/education/materials"),
      ]);

      setLiveClasses(liveResp.classes ?? []);
      setVideos(videosResp.videos ?? []);
      setMaterials(materialsResp.materials ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar dados de educacao");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const liveButtonLabel = useMemo(
    () => (editingLiveId ? "Salvar aula" : "Criar aula"),
    [editingLiveId]
  );
  const videoButtonLabel = useMemo(
    () => (editingVideoId ? "Salvar video" : "Criar video"),
    [editingVideoId]
  );
  const materialButtonLabel = useMemo(
    () => (editingMaterialId ? "Salvar material" : "Criar material"),
    [editingMaterialId]
  );

  async function submitLive(e: FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    setError(null);
    try {
      if (editingLiveId) {
        await apiRequest(`/api/v1/admin/education/live/${editingLiveId}`, {
          method: "PUT",
          body: liveForm,
        });
      } else {
        await apiRequest("/api/v1/admin/education/live", {
          method: "POST",
          body: liveForm,
        });
      }
      setLiveForm(DEFAULT_LIVE);
      setEditingLiveId(null);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar aula");
    } finally {
      setIsSaving(false);
    }
  }

  async function submitVideo(e: FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    setError(null);
    try {
      if (editingVideoId) {
        await apiRequest(`/api/v1/admin/education/videos/${editingVideoId}`, {
          method: "PUT",
          body: videoForm,
        });
      } else {
        await apiRequest("/api/v1/admin/education/videos", {
          method: "POST",
          body: videoForm,
        });
      }
      setVideoForm(DEFAULT_VIDEO);
      setEditingVideoId(null);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar video");
    } finally {
      setIsSaving(false);
    }
  }

  async function submitMaterial(e: FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    setError(null);
    try {
      if (!editingMaterialId && !materialFile) {
        throw new Error("Selecione um arquivo para criar material");
      }

      const payload: Record<string, unknown> = {
        ...materialMeta,
      };
      if (materialFile) {
        payload.file_name = materialFile.name;
        payload.file_content_type = materialFile.type;
        payload.file_content_base64 = await fileToBase64(materialFile);
      }

      if (editingMaterialId) {
        await apiRequest(`/api/v1/admin/education/materials/${editingMaterialId}`, {
          method: "PUT",
          body: payload,
        });
      } else {
        await apiRequest("/api/v1/admin/education/materials", {
          method: "POST",
          body: payload,
        });
      }

      setMaterialMeta(DEFAULT_MATERIAL_META);
      setMaterialFile(null);
      setEditingMaterialId(null);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar material");
    } finally {
      setIsSaving(false);
    }
  }

  async function removeItem(kind: "live" | "videos" | "materials", id: string) {
    setIsSaving(true);
    setError(null);
    try {
      await apiRequest(`/api/v1/admin/education/${kind}/${id}`, { method: "DELETE" });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao remover item");
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <AdminPageShell
      overline="Capital School"
      title="Gestao de"
      titleAccent="Educacao"
      subtitle="Gerencie aulas ao vivo, videos gravados e biblioteca de materiais."
      icon={<BookOpen className="size-5" />}
      error={error}
    >
      {isLoading ? (
        <div className="inline-flex items-center gap-2 text-data text-muted-foreground">
          <Loader2 className="size-4 animate-spin" /> Carregando dados...
        </div>
      ) : null}

      <Tabs defaultValue="live">
        <TabsList>
          <TabsTrigger value="live">Aulas ao vivo</TabsTrigger>
          <TabsTrigger value="videos">Videos</TabsTrigger>
          <TabsTrigger value="materials">Biblioteca</TabsTrigger>
        </TabsList>

        <TabsContent value="live" className="space-y-4">
          <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-base">Formulario de aula</CardTitle>
            </CardHeader>
            <CardContent>
              <form className="grid gap-3 md:grid-cols-2" onSubmit={submitLive}>
                <Input
                  required
                  placeholder="Titulo"
                  value={liveForm.title}
                  onChange={(e) => setLiveForm((prev) => ({ ...prev, title: e.target.value }))}
                />
                <Input
                  required
                  placeholder="Professor"
                  value={liveForm.professor}
                  onChange={(e) => setLiveForm((prev) => ({ ...prev, professor: e.target.value }))}
                />
                <Input
                  required
                  placeholder="Categoria"
                  value={liveForm.category}
                  onChange={(e) => setLiveForm((prev) => ({ ...prev, category: e.target.value }))}
                />
                <Input
                  required
                  placeholder="Link Zoom"
                  value={liveForm.zoom_link}
                  onChange={(e) => setLiveForm((prev) => ({ ...prev, zoom_link: e.target.value }))}
                />
                <Input
                  required
                  type="datetime-local"
                  value={liveForm.scheduled_at}
                  onChange={(e) => setLiveForm((prev) => ({ ...prev, scheduled_at: e.target.value }))}
                />
                <Input
                  required
                  type="number"
                  min={1}
                  value={liveForm.duration_minutes}
                  onChange={(e) => setLiveForm((prev) => ({ ...prev, duration_minutes: Number(e.target.value) }))}
                />
                <label className="flex flex-col gap-1 text-data">
                  Nivel
                  <select
                    className="h-9 rounded-md border border-input bg-background px-3 text-data"
                    value={liveForm.trader_level}
                    onChange={(e) =>
                      setLiveForm((prev) => ({ ...prev, trader_level: e.target.value as TraderLevel }))
                    }
                  >
                    {levelOptions()}
                  </select>
                </label>
                <label className="flex items-center gap-2 text-data">
                  <input
                    type="checkbox"
                    checked={liveForm.is_active}
                    onChange={(e) => setLiveForm((prev) => ({ ...prev, is_active: e.target.checked }))}
                  />
                  Ativo
                </label>
                <div className="md:col-span-2 flex gap-2">
                  <Button type="submit" disabled={isSaving}>
                    {isSaving ? <Loader2 className="size-4 animate-spin" /> : <Save className="size-4" />}
                    {liveButtonLabel}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      setEditingLiveId(null);
                      setLiveForm(DEFAULT_LIVE);
                    }}
                  >
                    <Plus className="size-4" /> Novo
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-base">Aulas cadastradas</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {liveClasses.length === 0 ? <p className="text-data text-muted-foreground">Sem aulas cadastradas.</p> : null}
              {liveClasses.map((item) => (
                <div key={item.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border/30 bg-card/30 p-3 transition-colors hover:bg-card/50">
                  <div>
                    <p className="text-data font-medium">{item.title}</p>
                    <p className="text-caption text-muted-foreground">
                      {item.professor} • {item.category} • {item.trader_level}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        setEditingLiveId(item.id);
                        setLiveForm({
                          ...item,
                          scheduled_at: item.scheduled_at?.slice(0, 16) ?? "",
                        });
                      }}
                    >
                      Editar
                    </Button>
                    <Button
                      type="button"
                      variant="destructive"
                      size="sm"
                      onClick={() => void removeItem("live", item.id)}
                    >
                      <Trash2 className="size-4" /> Excluir
                    </Button>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="videos" className="space-y-4">
          <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-base">Formulario de video</CardTitle>
            </CardHeader>
            <CardContent>
              <form className="grid gap-3 md:grid-cols-2" onSubmit={submitVideo}>
                <Input
                  required
                  placeholder="Titulo"
                  value={videoForm.title}
                  onChange={(e) => setVideoForm((prev) => ({ ...prev, title: e.target.value }))}
                />
                <Input
                  required
                  placeholder="Categoria"
                  value={videoForm.category}
                  onChange={(e) => setVideoForm((prev) => ({ ...prev, category: e.target.value }))}
                />
                <Input
                  required
                  placeholder="Assunto"
                  value={videoForm.subject}
                  onChange={(e) => setVideoForm((prev) => ({ ...prev, subject: e.target.value }))}
                />
                <Input
                  required
                  placeholder="Panda Video ID"
                  value={videoForm.panda_video_id}
                  onChange={(e) => setVideoForm((prev) => ({ ...prev, panda_video_id: e.target.value }))}
                />
                <Input
                  placeholder="Thumbnail URL (opcional)"
                  value={videoForm.thumbnail_url ?? ""}
                  onChange={(e) => setVideoForm((prev) => ({ ...prev, thumbnail_url: e.target.value }))}
                />
                <label className="flex flex-col gap-1 text-data">
                  Nivel
                  <select
                    className="h-9 rounded-md border border-input bg-background px-3 text-data"
                    value={videoForm.trader_level}
                    onChange={(e) =>
                      setVideoForm((prev) => ({ ...prev, trader_level: e.target.value as TraderLevel }))
                    }
                  >
                    {levelOptions()}
                  </select>
                </label>
                <label className="md:col-span-2 flex flex-col gap-1 text-data">
                  Descricao
                  <textarea
                    required
                    className="min-h-24 rounded-md border border-input bg-background px-3 py-2 text-data"
                    value={videoForm.description}
                    onChange={(e) => setVideoForm((prev) => ({ ...prev, description: e.target.value }))}
                  />
                </label>
                <label className="flex items-center gap-2 text-data">
                  <input
                    type="checkbox"
                    checked={videoForm.is_active}
                    onChange={(e) => setVideoForm((prev) => ({ ...prev, is_active: e.target.checked }))}
                  />
                  Ativo
                </label>
                <div className="md:col-span-2 flex gap-2">
                  <Button type="submit" disabled={isSaving}>
                    {isSaving ? <Loader2 className="size-4 animate-spin" /> : <Save className="size-4" />}
                    {videoButtonLabel}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      setEditingVideoId(null);
                      setVideoForm(DEFAULT_VIDEO);
                    }}
                  >
                    <Plus className="size-4" /> Novo
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-base">Videos cadastrados</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {videos.length === 0 ? <p className="text-data text-muted-foreground">Sem videos cadastrados.</p> : null}
              {videos.map((item) => (
                <div key={item.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border/30 bg-card/30 p-3 transition-colors hover:bg-card/50">
                  <div>
                    <p className="text-data font-medium">{item.title}</p>
                    <p className="text-caption text-muted-foreground">
                      {item.category} • {item.subject} • {item.trader_level}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        setEditingVideoId(item.id);
                        setVideoForm({
                          title: item.title,
                          description: item.description,
                          category: item.category,
                          subject: item.subject,
                          panda_video_id: item.panda_video_id,
                          trader_level: item.trader_level,
                          thumbnail_url: item.thumbnail_url ?? "",
                          is_active: item.is_active,
                        });
                      }}
                    >
                      Editar
                    </Button>
                    <Button
                      type="button"
                      variant="destructive"
                      size="sm"
                      onClick={() => void removeItem("videos", item.id)}
                    >
                      <Trash2 className="size-4" /> Excluir
                    </Button>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="materials" className="space-y-4">
          <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-base">Formulario de material</CardTitle>
            </CardHeader>
            <CardContent>
              <form className="grid gap-3 md:grid-cols-2" onSubmit={submitMaterial}>
                <Input
                  required
                  placeholder="Titulo"
                  value={materialMeta.title}
                  onChange={(e) => setMaterialMeta((prev) => ({ ...prev, title: e.target.value }))}
                />
                <Input
                  required
                  placeholder="Categoria"
                  value={materialMeta.category}
                  onChange={(e) => setMaterialMeta((prev) => ({ ...prev, category: e.target.value }))}
                />
                <label className="flex flex-col gap-1 text-data">
                  Nivel
                  <select
                    className="h-9 rounded-md border border-input bg-background px-3 text-data"
                    value={materialMeta.trader_level}
                    onChange={(e) =>
                      setMaterialMeta((prev) => ({ ...prev, trader_level: e.target.value as TraderLevel }))
                    }
                  >
                    {levelOptions()}
                  </select>
                </label>
                <label className="flex items-center gap-2 text-data">
                  <input
                    type="checkbox"
                    checked={materialMeta.is_active}
                    onChange={(e) => setMaterialMeta((prev) => ({ ...prev, is_active: e.target.checked }))}
                  />
                  Ativo
                </label>
                <label className="md:col-span-2 flex flex-col gap-1 text-data">
                  Descricao
                  <textarea
                    required
                    className="min-h-24 rounded-md border border-input bg-background px-3 py-2 text-data"
                    value={materialMeta.description}
                    onChange={(e) => setMaterialMeta((prev) => ({ ...prev, description: e.target.value }))}
                  />
                </label>
                <label className="md:col-span-2 flex flex-col gap-1 text-data">
                  Arquivo (PDF, XLSX ou CSV)
                  <input
                    type="file"
                    accept=".pdf,.xlsx,.csv,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv"
                    onChange={(e) => setMaterialFile(e.target.files?.[0] ?? null)}
                  />
                  {editingMaterialId ? (
                    <span className="text-caption text-muted-foreground">
                      Upload opcional ao editar. Envie novo arquivo apenas se quiser substituir.
                    </span>
                  ) : null}
                </label>
                <div className="md:col-span-2 flex gap-2">
                  <Button type="submit" disabled={isSaving}>
                    {isSaving ? <Loader2 className="size-4 animate-spin" /> : <Save className="size-4" />}
                    {materialButtonLabel}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      setEditingMaterialId(null);
                      setMaterialMeta(DEFAULT_MATERIAL_META);
                      setMaterialFile(null);
                    }}
                  >
                    <Plus className="size-4" /> Novo
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-base">Materiais cadastrados</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {materials.length === 0 ? <p className="text-data text-muted-foreground">Sem materiais cadastrados.</p> : null}
              {materials.map((item) => (
                <div key={item.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border/30 bg-card/30 p-3 transition-colors hover:bg-card/50">
                  <div>
                    <p className="text-data font-medium">{item.title}</p>
                    <p className="text-caption text-muted-foreground">
                      {item.category} • {item.file_type?.toUpperCase() ?? "-"} • {item.trader_level}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        setEditingMaterialId(item.id);
                        setMaterialMeta({
                          title: item.title,
                          description: item.description,
                          category: item.category,
                          trader_level: item.trader_level,
                          is_active: item.is_active,
                        });
                        setMaterialFile(null);
                      }}
                    >
                      Editar
                    </Button>
                    <Button
                      type="button"
                      variant="destructive"
                      size="sm"
                      onClick={() => void removeItem("materials", item.id)}
                    >
                      <Trash2 className="size-4" /> Excluir
                    </Button>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </AdminPageShell>
  );
}
