"use client";

import { useCallback, useEffect, useState } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Loader2,
  Search,
  Shield,
  Users,
  X,
} from "lucide-react";

import { AdminPageShell } from "@/components/admin/admin-page-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiRequest } from "@/lib/api-client";
import { cn } from "@/lib/utils";

/* ---------- Types ---------- */

type UserItem = {
  uid: string;
  email: string;
  name: string;
  role: string;
  trader_level: string;
  subscription_status: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  xp: number;
  rank: string;
  auth_subscription?: string;
  must_change_password?: boolean;
};

type UsersResponse = {
  users: UserItem[];
  pagination: {
    page: number;
    page_size: number;
    total: number;
    total_pages: number;
    has_next: boolean;
  };
};

/* ---------- Constants ---------- */

const ROLES = ["trader", "operador", "admin", "suporte"] as const;
const LEVELS = ["iniciante", "intermediario", "avancado"] as const;
const STATUSES = ["active", "cancelled"] as const;

const ROLE_COLORS: Record<string, string> = {
  admin: "bg-amber-500/10 text-amber-400 border-amber-500/20",
  operador: "bg-blue-500/10 text-blue-400 border-blue-500/20",
  suporte: "bg-purple-500/10 text-purple-400 border-purple-500/20",
  trader: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20",
};

const STATUS_COLORS: Record<string, string> = {
  active: "bg-profit/10 text-profit border-profit/20",
  cancelled: "bg-loss/10 text-loss border-loss/20",
};

/* ---------- Helpers ---------- */

function formatDate(iso: string): string {
  if (!iso) return "—";
  try {
    return new Intl.DateTimeFormat("pt-BR", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    }).format(new Date(iso));
  } catch {
    return "—";
  }
}

/* ---------- Component ---------- */

export default function AdminUsersPage() {
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [users, setUsers] = useState<UserItem[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);

  // Filters
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [levelFilter, setLevelFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  // Detail dialog
  const [selectedUser, setSelectedUser] = useState<UserItem | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const loadUsers = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      params.set("page", String(page));
      params.set("page_size", "20");
      if (search.trim()) params.set("search", search.trim());
      if (roleFilter) params.set("role", roleFilter);
      if (levelFilter) params.set("level", levelFilter);
      if (statusFilter) params.set("status", statusFilter);

      const data = await apiRequest<UsersResponse>(
        `/api/v1/admin/users?${params.toString()}`
      );
      setUsers(data.users ?? []);
      setTotalPages(data.pagination?.total_pages ?? 1);
      setTotal(data.pagination?.total ?? 0);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Falha ao carregar usuarios"
      );
    } finally {
      setIsLoading(false);
    }
  }, [page, search, roleFilter, levelFilter, statusFilter]);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers]);

  async function loadUserDetail(uid: string) {
    setDetailLoading(true);
    try {
      const user = await apiRequest<UserItem>(`/api/v1/admin/users/${uid}`);
      setSelectedUser(user);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Falha ao carregar detalhes"
      );
    } finally {
      setDetailLoading(false);
    }
  }

  async function handleRoleChange(uid: string, newRole: string) {
    setIsSaving(true);
    setError(null);
    try {
      const updated = await apiRequest<UserItem>(
        `/api/v1/admin/users/${uid}/role`,
        { method: "PATCH", body: { role: newRole } }
      );
      setSelectedUser(updated);
      await loadUsers();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Falha ao alterar role"
      );
    } finally {
      setIsSaving(false);
    }
  }

  async function handleStatusToggle(uid: string, isActive: boolean) {
    setIsSaving(true);
    setError(null);
    try {
      const updated = await apiRequest<UserItem>(
        `/api/v1/admin/users/${uid}/status`,
        { method: "PATCH", body: { is_active: isActive } }
      );
      setSelectedUser(updated);
      await loadUsers();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Falha ao alterar status do usuario"
      );
    } finally {
      setIsSaving(false);
    }
  }

  function resetFilters() {
    setSearch("");
    setRoleFilter("");
    setLevelFilter("");
    setStatusFilter("");
    setPage(1);
  }

  const hasFilters = search || roleFilter || levelFilter || statusFilter;

  return (
    <AdminPageShell
      overline="Gestao"
      title="Base de"
      titleAccent="Usuarios"
      subtitle="Visualize, filtre e gerencie os usuarios da plataforma."
      icon={<Users className="size-5" />}
      error={error}
    >
      {/* Filters */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-end gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground/50" />
            <Input
              placeholder="Buscar por nome ou email..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              className="pl-9 border-border/40 bg-card/60"
            />
          </div>
          <select
            className="h-9 rounded-md border border-border/40 bg-card/60 px-3 text-data text-foreground"
            value={roleFilter}
            onChange={(e) => {
              setRoleFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Todas roles</option>
            {ROLES.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
          <select
            className="h-9 rounded-md border border-border/40 bg-card/60 px-3 text-data text-foreground"
            value={levelFilter}
            onChange={(e) => {
              setLevelFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Todos niveis</option>
            {LEVELS.map((l) => (
              <option key={l} value={l}>
                {l}
              </option>
            ))}
          </select>
          <select
            className="h-9 rounded-md border border-border/40 bg-card/60 px-3 text-data text-foreground"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Todos status</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          {hasFilters ? (
            <Button variant="ghost" size="sm" onClick={resetFilters}>
              <X className="size-3.5" /> Limpar
            </Button>
          ) : null}
        </div>
        <p className="text-caption text-muted-foreground/60">
          {total} usuario{total !== 1 ? "s" : ""} encontrado{total !== 1 ? "s" : ""}
        </p>
      </div>

      {/* Table */}
      {isLoading ? (
        <div className="flex items-center justify-center py-16">
          <Loader2 className="size-5 animate-spin text-muted-foreground" />
        </div>
      ) : users.length === 0 ? (
        <div className="rounded-xl border border-border/30 bg-card/30 p-8 text-center">
          <p className="text-data text-muted-foreground">
            Nenhum usuario encontrado.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-border/40 bg-card/60 backdrop-blur-sm">
          <table className="w-full text-data">
            <thead>
              <tr className="border-b border-border/30 text-left text-caption font-medium uppercase tracking-wider text-muted-foreground">
                <th className="px-4 py-3">Usuario</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Nivel</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Cadastro</th>
              </tr>
            </thead>
            <tbody>
              {users.map((user) => (
                <tr
                  key={user.uid}
                  className="cursor-pointer border-b border-border/20 transition-colors last:border-0 hover:bg-card/80"
                  onClick={() => void loadUserDetail(user.uid)}
                >
                  <td className="px-4 py-3">
                    <div>
                      <p className="font-medium text-foreground">
                        {user.name || "—"}
                      </p>
                      <p className="text-caption text-muted-foreground/70">
                        {user.email}
                      </p>
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <Badge
                      variant="outline"
                      className={cn(
                        "text-[10px] font-medium uppercase",
                        ROLE_COLORS[user.role] ?? ""
                      )}
                    >
                      {user.role}
                    </Badge>
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">
                    {user.trader_level || "—"}
                  </td>
                  <td className="px-4 py-3">
                    <Badge
                      variant="outline"
                      className={cn(
                        "text-[10px] font-medium uppercase",
                        STATUS_COLORS[user.subscription_status] ?? ""
                      )}
                    >
                      {user.subscription_status || "—"}
                    </Badge>
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">
                    {formatDate(user.created_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 ? (
        <div className="flex items-center justify-between">
          <p className="text-caption text-muted-foreground/60">
            Pagina {page} de {totalPages}
          </p>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={page <= 1 || isLoading}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              <ChevronLeft className="size-3.5" /> Anterior
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={page >= totalPages || isLoading}
              onClick={() => setPage((p) => p + 1)}
            >
              Proxima <ChevronRight className="size-3.5" />
            </Button>
          </div>
        </div>
      ) : null}

      {/* User Detail Dialog (Overlay) */}
      {selectedUser ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm"
          onClick={() => setSelectedUser(null)}
        >
          <div
            className="relative mx-4 w-full max-w-lg rounded-xl border border-border/40 bg-card p-6 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            {detailLoading ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="size-5 animate-spin text-muted-foreground" />
              </div>
            ) : (
              <>
                {/* Header */}
                <div className="mb-6 flex items-start justify-between">
                  <div>
                    <div className="flex items-center gap-2">
                      <Shield className="size-4 text-primary/60" />
                      <p className="text-overline uppercase tracking-[0.15em] text-primary/70">
                        Detalhes do Usuario
                      </p>
                    </div>
                    <h3 className="mt-1 text-lg font-bold text-foreground">
                      {selectedUser.name || "Sem nome"}
                    </h3>
                    <p className="text-caption text-muted-foreground">
                      {selectedUser.email}
                    </p>
                  </div>
                  <button
                    className="rounded-lg p-1 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
                    onClick={() => setSelectedUser(null)}
                  >
                    <X className="size-4" />
                  </button>
                </div>

                {/* Info Grid */}
                <div className="mb-6 grid grid-cols-2 gap-3">
                  <InfoField label="UID" value={selectedUser.uid} />
                  <InfoField label="Nivel" value={selectedUser.trader_level || "—"} />
                  <InfoField label="Subscription" value={selectedUser.subscription_status || "—"} />
                  <InfoField label="XP" value={String(selectedUser.xp ?? 0)} />
                  <InfoField label="Rank" value={selectedUser.rank || "—"} />
                  <InfoField label="Ativo" value={selectedUser.is_active ? "Sim" : "Nao"} />
                  <InfoField label="Cadastro" value={formatDate(selectedUser.created_at)} />
                  <InfoField label="Atualizado" value={formatDate(selectedUser.updated_at)} />
                </div>

                {/* Actions */}
                <div className="space-y-3 border-t border-border/30 pt-4">
                  <div className="flex items-center gap-3">
                    <label className="text-caption font-medium text-muted-foreground">
                      Role:
                    </label>
                    <select
                      className="h-8 rounded-md border border-border/40 bg-background px-2 text-data"
                      value={selectedUser.role}
                      disabled={isSaving}
                      onChange={(e) =>
                        void handleRoleChange(selectedUser.uid, e.target.value)
                      }
                    >
                      {ROLES.map((r) => (
                        <option key={r} value={r}>
                          {r}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="flex items-center gap-3">
                    <label className="text-caption font-medium text-muted-foreground">
                      Status:
                    </label>
                    <Button
                      variant={selectedUser.is_active ? "destructive" : "default"}
                      size="sm"
                      disabled={isSaving}
                      onClick={() =>
                        void handleStatusToggle(
                          selectedUser.uid,
                          !selectedUser.is_active
                        )
                      }
                    >
                      {isSaving ? (
                        <Loader2 className="size-3.5 animate-spin" />
                      ) : null}
                      {selectedUser.is_active ? "Desativar" : "Reativar"}
                    </Button>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      ) : null}
    </AdminPageShell>
  );
}

/* ---------- Small Helper ---------- */

function InfoField({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground/50">
        {label}
      </p>
      <p className="text-data font-medium text-foreground">{value}</p>
    </div>
  );
}
