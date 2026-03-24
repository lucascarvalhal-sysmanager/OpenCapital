"use client";

import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ImagePlus, Loader2, Package, Pencil, Plus, Save, Trash2, X } from "lucide-react";

import { AdminPageShell } from "@/components/admin/admin-page-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiRequest } from "@/lib/api-client";

/* ---------- Types ---------- */

type Product = {
  id: string;
  name: string;
  slug: string;
  description: string;
  image_url: string;
  price_cash_cents: number;
  price_installment_total_cents: number;
  installments: number;
  payment_methods: string[];
  status: string;
  created_at: string;
  updated_at: string;
  created_by: string;
};

type ProductsResponse = {
  products: Product[];
  pagination: {
    page: number;
    page_size: number;
    total: number;
    total_pages: number;
  };
};

type ProductForm = {
  name: string;
  slug: string;
  description: string;
  image_url: string;
  price_cash_cents: number;
  price_installment_total_cents: number;
  installments: number;
  payment_methods: string[];
  status: string;
};

const DEFAULT_FORM: ProductForm = {
  name: "",
  slug: "",
  description: "",
  image_url: "",
  price_cash_cents: 0,
  price_installment_total_cents: 0,
  installments: 1,
  payment_methods: ["pix", "card"],
  status: "active",
};

/* ---------- Helpers ---------- */

function slugify(text: string): string {
  return text
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

function fmtBRL(cents: number): string {
  return (cents / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function fmtDate(iso: string): string {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleDateString("pt-BR");
  } catch {
    return "—";
  }
}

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

/* ---------- Page ---------- */

export default function AdminProductsPage() {
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [products, setProducts] = useState<Product[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState<ProductForm>(DEFAULT_FORM);
  const [showForm, setShowForm] = useState(false);
  const [autoSlug, setAutoSlug] = useState(true);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const loadData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ page: String(page), page_size: "20" });
      if (statusFilter) params.set("status", statusFilter);
      const data = await apiRequest<ProductsResponse>(`/api/v1/admin/products?${params}`);
      setProducts(data.products ?? []);
      setTotalPages(data.pagination?.total_pages ?? 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar produtos");
    } finally {
      setIsLoading(false);
    }
  }, [page, statusFilter]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const buttonLabel = useMemo(
    () => (editingId ? "Salvar produto" : "Criar produto"),
    [editingId],
  );

  function handleNameChange(name: string) {
    setForm((prev) => ({
      ...prev,
      name,
      ...(autoSlug ? { slug: slugify(name) } : {}),
    }));
  }

  function handleSlugChange(slug: string) {
    setAutoSlug(false);
    setForm((prev) => ({ ...prev, slug }));
  }

  function togglePaymentMethod(method: string) {
    setForm((prev) => {
      const has = prev.payment_methods.includes(method);
      const next = has
        ? prev.payment_methods.filter((m) => m !== method)
        : [...prev.payment_methods, method];
      return { ...prev, payment_methods: next };
    });
  }

  function startNew() {
    setEditingId(null);
    setForm(DEFAULT_FORM);
    setAutoSlug(true);
    setImageFile(null);
    setImagePreview(null);
    setShowForm(true);
  }

  function startEdit(product: Product) {
    setEditingId(product.id);
    setForm({
      name: product.name,
      slug: product.slug,
      description: product.description,
      image_url: product.image_url,
      price_cash_cents: product.price_cash_cents,
      price_installment_total_cents: product.price_installment_total_cents,
      installments: product.installments,
      payment_methods: product.payment_methods,
      status: product.status,
    });
    setAutoSlug(false);
    setImageFile(null);
    setImagePreview(product.image_url || null);
    setShowForm(true);
  }

  function cancelForm() {
    setShowForm(false);
    setEditingId(null);
    setForm(DEFAULT_FORM);
    setAutoSlug(true);
    setImageFile(null);
    setImagePreview(null);
  }

  function handleImageSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setImageFile(file);
    setImagePreview(URL.createObjectURL(file));
  }

  function clearImage() {
    setImageFile(null);
    setImagePreview(null);
    setForm((f) => ({ ...f, image_url: "" }));
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    setError(null);
    try {
      const body: Record<string, unknown> = { ...form };
      if (imageFile) {
        body.image_base64 = await fileToBase64(imageFile);
        body.image_file_name = imageFile.name;
      }

      if (editingId) {
        await apiRequest(`/api/v1/admin/products/${editingId}`, {
          method: "PATCH",
          body,
        });
      } else {
        await apiRequest("/api/v1/admin/products", {
          method: "POST",
          body,
        });
      }
      cancelForm();
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar produto");
    } finally {
      setIsSaving(false);
    }
  }

  async function handleDelete(productId: string) {
    if (!confirm("Tem certeza que deseja excluir este produto?")) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/admin/products/${productId}`, { method: "DELETE" });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao excluir produto");
    }
  }

  return (
    <AdminPageShell
      overline="Catalogo de"
      title="Gestao de"
      titleAccent="Produtos"
      subtitle="Cadastre, edite e gerencie produtos disponiveis para venda no checkout."
      icon={<Package className="size-5" />}
      error={error}
    >
      {/* ─── Actions ─── */}
      <div className="mb-6 flex flex-wrap items-center gap-3">
        <Button onClick={startNew} size="sm" className="gap-1.5">
          <Plus className="size-3.5" />
          Novo Produto
        </Button>

        <select
          value={statusFilter}
          onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
          className="h-8 rounded-md border border-border bg-card px-2 text-[13px] text-foreground"
        >
          <option value="">Todos os status</option>
          <option value="active">Ativo</option>
          <option value="inactive">Inativo</option>
        </select>
      </div>

      {/* ─── Form ─── */}
      {showForm && (
        <Card className="mb-6 border-primary/20">
          <CardHeader className="pb-4">
            <CardTitle className="text-data">
              {editingId ? "Editar Produto" : "Novo Produto"}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-caption font-medium text-muted-foreground">Nome *</label>
                  <Input
                    value={form.name}
                    onChange={(e) => handleNameChange(e.target.value)}
                    placeholder="Nome do produto"
                    required
                  />
                </div>
                <div>
                  <label className="mb-1 block text-caption font-medium text-muted-foreground">Slug *</label>
                  <Input
                    value={form.slug}
                    onChange={(e) => handleSlugChange(e.target.value)}
                    placeholder="slug-do-produto"
                    required
                    pattern="^[a-z0-9]+(?:-[a-z0-9]+)*$"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-caption font-medium text-muted-foreground">Descricao *</label>
                <textarea
                  value={form.description}
                  onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
                  placeholder="Descricao do produto"
                  required
                  rows={3}
                  className="w-full rounded-md border border-border bg-card px-3 py-2 text-data text-foreground placeholder:text-muted-foreground/50 focus:outline-none focus:ring-1 focus:ring-primary"
                />
              </div>

              <div>
                <label className="mb-1 block text-caption font-medium text-muted-foreground">Imagem do Produto</label>
                {imagePreview ? (
                  <div className="relative inline-block">
                    <img
                      src={imagePreview}
                      alt="Preview"
                      className="h-32 w-auto rounded-lg border border-border object-cover"
                    />
                    <button
                      type="button"
                      onClick={clearImage}
                      className="absolute -right-2 -top-2 flex size-6 items-center justify-center rounded-full bg-foreground text-background hover:bg-foreground/80"
                    >
                      <X className="size-3.5" />
                    </button>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    className="flex h-32 w-full items-center justify-center gap-2 rounded-lg border-2 border-dashed border-border text-caption text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
                  >
                    <ImagePlus className="size-5" />
                    Clique para selecionar imagem
                  </button>
                )}
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/png,image/jpeg,image/webp,image/gif"
                  onChange={handleImageSelect}
                  className="hidden"
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label className="mb-1 block text-caption font-medium text-muted-foreground">Preco a Vista (centavos) *</label>
                  <Input
                    type="number"
                    value={form.price_cash_cents || ""}
                    onChange={(e) => setForm((f) => ({ ...f, price_cash_cents: parseInt(e.target.value) || 0 }))}
                    placeholder="29900"
                    required
                    min={1}
                  />
                  {form.price_cash_cents > 0 && (
                    <p className="mt-1 text-[11px] text-muted-foreground">{fmtBRL(form.price_cash_cents)}</p>
                  )}
                </div>
                <div>
                  <label className="mb-1 block text-caption font-medium text-muted-foreground">Preco Parcelado Total (centavos) *</label>
                  <Input
                    type="number"
                    value={form.price_installment_total_cents || ""}
                    onChange={(e) => setForm((f) => ({ ...f, price_installment_total_cents: parseInt(e.target.value) || 0 }))}
                    placeholder="35880"
                    required
                    min={1}
                  />
                  {form.price_installment_total_cents > 0 && (
                    <p className="mt-1 text-[11px] text-muted-foreground">{fmtBRL(form.price_installment_total_cents)}</p>
                  )}
                </div>
                <div>
                  <label className="mb-1 block text-caption font-medium text-muted-foreground">Parcelas *</label>
                  <Input
                    type="number"
                    value={form.installments}
                    onChange={(e) => setForm((f) => ({ ...f, installments: parseInt(e.target.value) || 1 }))}
                    required
                    min={1}
                  />
                  {form.price_installment_total_cents > 0 && form.installments > 0 && (
                    <p className="mt-1 text-[11px] text-muted-foreground">
                      {form.installments}x de {fmtBRL(Math.round(form.price_installment_total_cents / form.installments))}
                    </p>
                  )}
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-caption font-medium text-muted-foreground">Formas de Pagamento *</label>
                  <div className="flex gap-4">
                    <label className="flex items-center gap-2 text-data">
                      <input
                        type="checkbox"
                        checked={form.payment_methods.includes("pix")}
                        onChange={() => togglePaymentMethod("pix")}
                        className="rounded border-border"
                      />
                      PIX
                    </label>
                    <label className="flex items-center gap-2 text-data">
                      <input
                        type="checkbox"
                        checked={form.payment_methods.includes("card")}
                        onChange={() => togglePaymentMethod("card")}
                        className="rounded border-border"
                      />
                      Cartao
                    </label>
                  </div>
                </div>
                <div>
                  <label className="mb-1 block text-caption font-medium text-muted-foreground">Status *</label>
                  <select
                    value={form.status}
                    onChange={(e) => setForm((f) => ({ ...f, status: e.target.value }))}
                    className="h-9 w-full rounded-md border border-border bg-card px-3 text-data text-foreground"
                  >
                    <option value="active">Ativo</option>
                    <option value="inactive">Inativo</option>
                  </select>
                </div>
              </div>

              <div className="flex gap-2 pt-2">
                <Button type="submit" disabled={isSaving} size="sm" className="gap-1.5">
                  {isSaving ? <Loader2 className="size-3.5 animate-spin" /> : <Save className="size-3.5" />}
                  {buttonLabel}
                </Button>
                <Button type="button" variant="outline" size="sm" onClick={cancelForm}>
                  Cancelar
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {/* ─── Table ─── */}
      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="h-16 animate-pulse rounded-lg bg-muted/30" />
          ))}
        </div>
      ) : products.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 text-center">
          <Package className="mb-3 size-10 text-muted-foreground/30" />
          <p className="text-data text-muted-foreground">Nenhum produto cadastrado</p>
          <p className="mt-1 text-caption text-muted-foreground/60">
            Clique em &quot;Novo Produto&quot; para comecar.
          </p>
        </div>
      ) : (
        <>
          <div className="overflow-x-auto rounded-lg border border-border/40">
            <table className="w-full text-data">
              <thead>
                <tr className="border-b border-border/30 bg-muted/20">
                  <th className="px-4 py-3 text-left text-caption font-semibold uppercase tracking-wider text-muted-foreground">Nome</th>
                  <th className="hidden px-4 py-3 text-left text-caption font-semibold uppercase tracking-wider text-muted-foreground sm:table-cell">Slug</th>
                  <th className="px-4 py-3 text-right text-caption font-semibold uppercase tracking-wider text-muted-foreground">Preco a Vista</th>
                  <th className="px-4 py-3 text-center text-caption font-semibold uppercase tracking-wider text-muted-foreground">Status</th>
                  <th className="hidden px-4 py-3 text-left text-caption font-semibold uppercase tracking-wider text-muted-foreground md:table-cell">Criado em</th>
                  <th className="px-4 py-3 text-right text-caption font-semibold uppercase tracking-wider text-muted-foreground">Acoes</th>
                </tr>
              </thead>
              <tbody>
                {products.map((product) => (
                  <tr key={product.id} className="border-b border-border/20 transition-colors hover:bg-muted/10">
                    <td className="px-4 py-3 font-medium">{product.name}</td>
                    <td className="hidden px-4 py-3 font-mono text-caption text-muted-foreground sm:table-cell">{product.slug}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{fmtBRL(product.price_cash_cents)}</td>
                    <td className="px-4 py-3 text-center">
                      {product.status === "active" ? (
                        <Badge variant="outline" className="border-emerald-500/30 text-emerald-400">ativo</Badge>
                      ) : (
                        <Badge variant="secondary">inativo</Badge>
                      )}
                    </td>
                    <td className="hidden px-4 py-3 text-caption text-muted-foreground md:table-cell">{fmtDate(product.created_at)}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex items-center justify-end gap-1">
                        <Button variant="ghost" size="sm" onClick={() => startEdit(product)} className="h-7 w-7 p-0">
                          <Pencil className="size-3.5" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => handleDelete(product.id)} className="h-7 w-7 p-0 text-loss hover:text-loss">
                          <Trash2 className="size-3.5" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* ─── Pagination ─── */}
          {totalPages > 1 && (
            <div className="mt-4 flex items-center justify-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
              >
                Anterior
              </Button>
              <span className="text-caption text-muted-foreground">
                {page} / {totalPages}
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
              >
                Proximo
              </Button>
            </div>
          )}
        </>
      )}
    </AdminPageShell>
  );
}
