"use client";

import { FormEvent, useCallback, useState } from "react";
import { AlertCircle, ArrowRight, Loader2, UserCircle } from "lucide-react";

import { ApiError, apiPut } from "@/lib/api-client";
import { useViaCep } from "@/hooks/use-viacep";

export type UserProfile = {
  uid: string;
  email: string;
  name: string;
  cpf: string;
  phone: string;
  birth_date: string;
  cep: string;
  street: string;
  number: string;
  complement: string;
  neighborhood: string;
  city: string;
  state: string;
  profile_complete: boolean;
};

type Props = {
  profile: UserProfile;
  onComplete: () => void;
};

function maskCpf(v: string) {
  const d = v.replace(/\D/g, "").slice(0, 11);
  if (d.length <= 3) return d;
  if (d.length <= 6) return `${d.slice(0, 3)}.${d.slice(3)}`;
  if (d.length <= 9) return `${d.slice(0, 3)}.${d.slice(3, 6)}.${d.slice(6)}`;
  return `${d.slice(0, 3)}.${d.slice(3, 6)}.${d.slice(6, 9)}-${d.slice(9)}`;
}

function maskPhone(v: string) {
  const d = v.replace(/\D/g, "").slice(0, 11);
  if (d.length <= 2) return d;
  if (d.length <= 7) return `(${d.slice(0, 2)}) ${d.slice(2)}`;
  return `(${d.slice(0, 2)}) ${d.slice(2, 3)} ${d.slice(3, 7)}-${d.slice(7)}`;
}

function maskCep(v: string) {
  const d = v.replace(/\D/g, "").slice(0, 8);
  if (d.length <= 5) return d;
  return `${d.slice(0, 5)}-${d.slice(5)}`;
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="mb-[6px] block text-[13px] font-medium text-[var(--color-foreground)]">{label}</label>
      {children}
    </div>
  );
}

export function ProfileCompletionForm({ profile, onComplete }: Props) {
  const { loading: cepLoading, error: cepError, fetchAddress } = useViaCep();
  const [form, setForm] = useState({
    name: profile.name || "",
    birth_date: profile.birth_date || "",
    cpf: profile.cpf ? maskCpf(profile.cpf) : "",
    phone: profile.phone ? maskPhone(profile.phone) : "",
    cep: profile.cep ? maskCep(profile.cep) : "",
    street: profile.street || "",
    number: profile.number || "",
    complement: profile.complement || "",
    neighborhood: profile.neighborhood || "",
    city: profile.city || "",
    state: profile.state || "",
    accepts_notifications: false,
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function set<K extends keyof typeof form>(k: K, v: (typeof form)[K]) {
    setForm((p) => ({ ...p, [k]: v }));
  }

  const handleCep = useCallback(async (raw: string) => {
    set("cep", maskCep(raw));
    const digits = raw.replace(/\D/g, "");
    if (digits.length === 8) {
      const data = await fetchAddress(digits);
      if (data) {
        setForm((p) => ({ ...p, street: data.logradouro, neighborhood: data.bairro, city: data.localidade, state: data.uf }));
      }
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchAddress]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await apiPut("/api/v1/checkout/update-profile", {
        uid: profile.uid,
        name: form.name.trim(),
        birth_date: form.birth_date,
        cpf: form.cpf.replace(/\D/g, ""),
        phone: form.phone.replace(/\D/g, ""),
        cep: form.cep.replace(/\D/g, ""),
        street: form.street.trim(),
        number: form.number.trim(),
        complement: form.complement.trim() || null,
        neighborhood: form.neighborhood.trim(),
        city: form.city.trim(),
        state: form.state.trim(),
        accepts_notifications: form.accepts_notifications,
      });
      onComplete();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Falha ao salvar dados.");
    } finally {
      setSaving(false);
    }
  }

  const needsPersonalInfo = !profile.name || !profile.birth_date || !profile.cpf || !profile.phone;
  const needsAddress = !profile.cep || !profile.street || !profile.city;

  return (
    <div className="animate-fade-up">
      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="flex items-start gap-4">
          <div className="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-[var(--color-primary-soft)]">
            <UserCircle className="size-6 text-[var(--color-primary)]" />
          </div>
          <div>
            <h3 className="text-[20px] font-bold tracking-tight text-[var(--color-foreground)]">Complete seus dados</h3>
            <p className="mt-1 text-[13px] text-[var(--color-muted-foreground)]">
              Precisamos de algumas informacoes adicionais para processar o pagamento.
            </p>
          </div>
        </div>

        {error && (
          <div className="flex items-start gap-3 rounded-xl border border-[var(--color-error)]/15 bg-[var(--color-error)]/[0.04] px-4 py-3.5 text-[13px] leading-snug text-[var(--color-error)]">
            <AlertCircle className="mt-0.5 size-4 shrink-0" /> <span>{error}</span>
          </div>
        )}

        {/* Info pessoal */}
        {needsPersonalInfo && (
          <div className="stagger-children space-y-4">
            <p className="section-label">1. Informacoes pessoais</p>

            {!profile.name && (
              <Field label="Nome completo">
                <input type="text" value={form.name} onChange={(e) => set("name", e.target.value)}
                  className="input-field" placeholder="Seu nome completo" required />
              </Field>
            )}

            {!profile.birth_date && (
              <Field label="Data de nascimento">
                <input type="date" value={form.birth_date} onChange={(e) => set("birth_date", e.target.value)}
                  className="input-field" required />
              </Field>
            )}

            <div className="grid gap-4 sm:grid-cols-2">
              {!profile.cpf && (
                <Field label="CPF">
                  <input type="text" value={form.cpf} onChange={(e) => set("cpf", maskCpf(e.target.value))}
                    className="input-field" placeholder="000.000.000-00" required inputMode="numeric" />
                </Field>
              )}
              {!profile.phone && (
                <Field label="Celular">
                  <input type="text" value={form.phone} onChange={(e) => set("phone", maskPhone(e.target.value))}
                    className="input-field" placeholder="(00) 0 0000-0000" required inputMode="numeric" />
                </Field>
              )}
            </div>
          </div>
        )}

        {/* Endereco */}
        {needsAddress && (
          <div className="stagger-children space-y-4">
            <p className="section-label">{needsPersonalInfo ? "2." : "1."} Endereco</p>

            <Field label="CEP">
              <div className="relative">
                <input type="text" value={form.cep} onChange={(e) => handleCep(e.target.value)}
                  className="input-field" required inputMode="numeric" />
                {cepLoading && <Loader2 className="absolute right-3 top-3.5 size-4 animate-spin text-[var(--color-muted-foreground)]" />}
              </div>
              {cepError && <p className="mt-1 text-[12px] text-[var(--color-error)]">{cepError}</p>}
            </Field>

            <div className="grid gap-4 sm:grid-cols-[1fr_120px]">
              <Field label="Endereco">
                <input type="text" value={form.street} onChange={(e) => set("street", e.target.value)}
                  className="input-field" required />
              </Field>
              <Field label="Numero">
                <input type="text" value={form.number} onChange={(e) => set("number", e.target.value)}
                  className="input-field" required />
              </Field>
            </div>

            <Field label="Complemento">
              <input type="text" value={form.complement} onChange={(e) => set("complement", e.target.value)}
                className="input-field" />
            </Field>

            <Field label="Bairro">
              <input type="text" value={form.neighborhood} onChange={(e) => set("neighborhood", e.target.value)}
                className="input-field" required />
            </Field>

            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Cidade">
                <input type="text" value={form.city} onChange={(e) => set("city", e.target.value)}
                  className="input-field" required readOnly={!!form.city && form.cep.replace(/\D/g, "").length === 8} />
              </Field>
              <Field label="Estado">
                <input type="text" value={form.state} onChange={(e) => set("state", e.target.value)}
                  className="input-field" required readOnly={!!form.state && form.cep.replace(/\D/g, "").length === 8} />
              </Field>
            </div>
          </div>
        )}

        <button type="submit" className="cta-primary" disabled={saving}>
          {saving && <Loader2 className="size-[18px] animate-spin" />}
          Salvar e continuar para pagamento <ArrowRight className="size-[18px]" />
        </button>
      </form>
    </div>
  );
}
