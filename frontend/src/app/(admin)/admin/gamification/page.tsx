"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { ArrowLeft, Loader2, Plus, RefreshCw, Save, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { apiRequest } from "@/lib/api-client";

/* ---------- Types ---------- */

type Mission = {
  id: string;
  title: string;
  description: string;
  xp_reward: number;
  type: "daily" | "weekly";
  criteria: Record<string, unknown>;
  is_active: boolean;
};

type RankConfig = {
  thresholds: Record<string, number>;
  updated_at: string | null;
  updated_by: string | null;
};

/* ---------- Defaults ---------- */

type MissionType = "daily" | "weekly";

const DEFAULT_MISSION: { title: string; description: string; xp_reward: number; type: MissionType; is_active: boolean } = {
  title: "",
  description: "",
  xp_reward: 10,
  type: "daily",
  is_active: true,
};

/* ---------- Component ---------- */

export default function AdminGamificationPage() {
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Missions
  const [missions, setMissions] = useState<Mission[]>([]);
  const [editingMissionId, setEditingMissionId] = useState<string | null>(null);
  const [missionForm, setMissionForm] = useState(DEFAULT_MISSION);

  // Rank config
  const [rankConfig, setRankConfig] = useState<RankConfig | null>(null);
  const [rankForm, setRankForm] = useState<Record<string, number>>({});

  // Leaderboard
  const [isRecalculating, setIsRecalculating] = useState(false);

  const loadData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [missionsResp, rankResp] = await Promise.all([
        apiRequest<Mission[]>("/api/v1/admin/gamification/missions"),
        apiRequest<RankConfig>("/api/v1/admin/gamification/rank-config"),
      ]);
      setMissions(missionsResp ?? []);
      setRankConfig(rankResp);
      setRankForm(rankResp?.thresholds ?? {});
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar dados de gamificacao");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const missionButtonLabel = editingMissionId ? "Salvar missao" : "Criar missao";

  /* ---------- Mission CRUD ---------- */

  async function submitMission(e: FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    setError(null);
    try {
      const body = {
        title: missionForm.title,
        description: missionForm.description,
        xpReward: missionForm.xp_reward,
        type: missionForm.type,
        isActive: missionForm.is_active,
      };

      if (editingMissionId) {
        await apiRequest(`/api/v1/admin/gamification/missions/${editingMissionId}`, {
          method: "PATCH",
          body,
        });
      } else {
        await apiRequest("/api/v1/admin/gamification/missions", {
          method: "POST",
          body,
        });
      }
      setMissionForm(DEFAULT_MISSION);
      setEditingMissionId(null);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar missao");
    } finally {
      setIsSaving(false);
    }
  }

  async function removeMission(id: string) {
    setIsSaving(true);
    setError(null);
    try {
      await apiRequest(`/api/v1/admin/gamification/missions/${id}`, { method: "DELETE" });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao remover missao");
    } finally {
      setIsSaving(false);
    }
  }

  /* ---------- Rank Config ---------- */

  async function submitRankConfig(e: FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    setError(null);
    try {
      await apiRequest("/api/v1/admin/gamification/rank-config", {
        method: "PUT",
        body: { thresholds: rankForm },
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar configuracao de ranks");
    } finally {
      setIsSaving(false);
    }
  }

  function addRank() {
    const name = prompt("Nome do rank:");
    if (!name?.trim()) return;
    const threshold = prompt("XP minimo:");
    if (threshold === null) return;
    setRankForm((prev) => ({ ...prev, [name.trim()]: Number(threshold) || 0 }));
  }

  function removeRank(name: string) {
    setRankForm((prev) => {
      const next = { ...prev };
      delete next[name];
      return next;
    });
  }

  /* ---------- Leaderboard ---------- */

  async function recalculateLeaderboard() {
    setIsRecalculating(true);
    setError(null);
    try {
      await apiRequest("/api/v1/admin/gamification/leaderboard/recalculate", {
        method: "POST",
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao recalcular leaderboard");
    } finally {
      setIsRecalculating(false);
    }
  }

  /* ---------- Render ---------- */

  const sortedRanks = Object.entries(rankForm).sort(([, a], [, b]) => a - b);

  return (
    <main className="mx-auto max-w-7xl space-y-6 p-6">
      <div className="space-y-2">
        <Link
          href="/admin"
          className="inline-flex items-center gap-1 text-data text-muted-foreground transition-colors hover:text-foreground"
        >
          <ArrowLeft className="size-4" /> Voltar para admin
        </Link>
        <h1 className="text-h1 tracking-tight">Admin de Gamificacao</h1>
        <p className="text-data text-muted-foreground">
          Gerencie missoes, configuracao de ranks e leaderboard.
        </p>
      </div>

      {error ? <p className="text-data text-destructive">{error}</p> : null}
      {isLoading ? (
        <div className="inline-flex items-center gap-2 text-data text-muted-foreground">
          <Loader2 className="size-4 animate-spin" /> Carregando dados...
        </div>
      ) : null}

      <Tabs defaultValue="missions">
        <TabsList>
          <TabsTrigger value="missions">Missoes</TabsTrigger>
          <TabsTrigger value="ranks">Ranks</TabsTrigger>
          <TabsTrigger value="leaderboard">Leaderboard</TabsTrigger>
        </TabsList>

        {/* ---- MISSIONS TAB ---- */}
        <TabsContent value="missions" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Formulario de missao</CardTitle>
            </CardHeader>
            <CardContent>
              <form className="grid gap-3 md:grid-cols-2" onSubmit={submitMission}>
                <Input
                  required
                  placeholder="Titulo"
                  value={missionForm.title}
                  onChange={(e) => setMissionForm((prev) => ({ ...prev, title: e.target.value }))}
                />
                <Input
                  required
                  type="number"
                  min={1}
                  placeholder="XP Reward"
                  value={missionForm.xp_reward}
                  onChange={(e) =>
                    setMissionForm((prev) => ({ ...prev, xp_reward: Number(e.target.value) }))
                  }
                />
                <label className="flex flex-col gap-1 text-data">
                  Tipo
                  <select
                    className="h-9 rounded-md border border-input bg-background px-3 text-data"
                    value={missionForm.type}
                    onChange={(e) =>
                      setMissionForm((prev) => ({
                        ...prev,
                        type: e.target.value as MissionType,
                      }))
                    }
                  >
                    <option value="daily">Diaria</option>
                    <option value="weekly">Semanal</option>
                  </select>
                </label>
                <label className="flex items-center gap-2 text-data">
                  <input
                    type="checkbox"
                    checked={missionForm.is_active}
                    onChange={(e) =>
                      setMissionForm((prev) => ({ ...prev, is_active: e.target.checked }))
                    }
                  />
                  Ativa
                </label>
                <label className="flex flex-col gap-1 text-data md:col-span-2">
                  Descricao
                  <textarea
                    className="min-h-16 rounded-md border border-input bg-background px-3 py-2 text-data"
                    value={missionForm.description}
                    onChange={(e) =>
                      setMissionForm((prev) => ({ ...prev, description: e.target.value }))
                    }
                  />
                </label>
                <div className="flex gap-2 md:col-span-2">
                  <Button type="submit" disabled={isSaving}>
                    {isSaving ? (
                      <Loader2 className="size-4 animate-spin" />
                    ) : (
                      <Save className="size-4" />
                    )}
                    {missionButtonLabel}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      setEditingMissionId(null);
                      setMissionForm(DEFAULT_MISSION);
                    }}
                  >
                    <Plus className="size-4" /> Nova
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Missoes cadastradas</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {missions.length === 0 ? (
                <p className="text-data text-muted-foreground">Nenhuma missao cadastrada.</p>
              ) : null}
              {missions.map((item) => (
                <div
                  key={item.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-md border p-3"
                >
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2">
                      <p className="text-data font-medium">{item.title}</p>
                      <Badge variant={item.is_active ? "default" : "secondary"}>
                        {item.is_active ? "Ativa" : "Inativa"}
                      </Badge>
                      <Badge variant="outline">{item.type}</Badge>
                    </div>
                    <p className="text-caption text-muted-foreground">
                      {item.xp_reward} XP{item.description ? ` • ${item.description}` : ""}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        setEditingMissionId(item.id);
                        setMissionForm({
                          title: item.title,
                          description: item.description ?? "",
                          xp_reward: item.xp_reward,
                          type: item.type,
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
                      onClick={() => void removeMission(item.id)}
                    >
                      <Trash2 className="size-4" /> Excluir
                    </Button>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>

        {/* ---- RANKS TAB ---- */}
        <TabsContent value="ranks" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Configuracao de Ranks</CardTitle>
            </CardHeader>
            <CardContent>
              <form className="space-y-4" onSubmit={submitRankConfig}>
                <div className="space-y-2">
                  {sortedRanks.length === 0 ? (
                    <p className="text-data text-muted-foreground">
                      Nenhum rank configurado. Adicione ranks abaixo.
                    </p>
                  ) : null}
                  {sortedRanks.map(([name, threshold]) => (
                    <div key={name} className="flex items-center gap-3">
                      <span className="w-32 text-data font-medium">{name}</span>
                      <Input
                        type="number"
                        min={0}
                        className="w-32"
                        value={threshold}
                        onChange={(e) =>
                          setRankForm((prev) => ({ ...prev, [name]: Number(e.target.value) }))
                        }
                      />
                      <span className="text-caption text-muted-foreground">XP minimo</span>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => removeRank(name)}
                      >
                        <Trash2 className="size-4 text-destructive" />
                      </Button>
                    </div>
                  ))}
                </div>
                <div className="flex gap-2">
                  <Button type="submit" disabled={isSaving}>
                    {isSaving ? (
                      <Loader2 className="size-4 animate-spin" />
                    ) : (
                      <Save className="size-4" />
                    )}
                    Salvar ranks
                  </Button>
                  <Button type="button" variant="outline" onClick={addRank}>
                    <Plus className="size-4" /> Adicionar rank
                  </Button>
                </div>
                {rankConfig?.updated_at ? (
                  <p className="text-caption text-muted-foreground">
                    Ultima atualizacao: {rankConfig.updated_at}
                    {rankConfig.updated_by ? ` por ${rankConfig.updated_by}` : ""}
                  </p>
                ) : null}
              </form>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ---- LEADERBOARD TAB ---- */}
        <TabsContent value="leaderboard" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Leaderboard</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-data text-muted-foreground">
                O leaderboard semanal e calculado com base nos eventos de XP da semana atual.
                Use o botao abaixo para recalcular manualmente.
              </p>
              <Button
                variant="outline"
                disabled={isRecalculating}
                onClick={() => void recalculateLeaderboard()}
              >
                {isRecalculating ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : (
                  <RefreshCw className="size-4" />
                )}
                Recalcular leaderboard
              </Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </main>
  );
}
