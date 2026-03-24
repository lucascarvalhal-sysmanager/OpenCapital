"use client";

import { FormEvent, useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, ArrowRight, Loader2 } from "lucide-react";

import { ApiError, apiPost } from "@/lib/api-client";
import { useViaCep } from "@/hooks/use-viacep";
import { SecurityBadges } from "@/components/SecurityBadges";

type RegistrationFormProps = {
  productSlug: string;
};

type FormData = {
  name: string;
  email: string;
  phone: string;
  password: string;
  birth_date: string;
  cpf: string;
  cep: string;
  street: string;
  number: string;
  complement: string;
  neighborhood: string;
  city: string;
  state: string;
  accepts_terms: boolean;
  accepts_notifications: boolean;
};

const INITIAL: FormData = {
  name: "", email: "", phone: "", password: "", birth_date: "", cpf: "",
  cep: "", street: "", number: "", complement: "", neighborhood: "",
  city: "", state: "", accepts_terms: false, accepts_notifications: false,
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

export function RegistrationForm({ productSlug }: RegistrationFormProps) {
  const router = useRouter();
  const { loading: cepLoading, error: cepError, fetchAddress } = useViaCep();
  const [form, setForm] = useState<FormData>(INITIAL);
  const [step, setStep] = useState<"lead" | "full">("lead");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function set<K extends keyof FormData>(k: K, v: FormData[K]) {
    setForm((p) => ({ ...p, [k]: v }));
  }

  function handleLead(e: FormEvent) {
    e.preventDefault();
    if (!form.name.trim() || !form.email.trim() || !form.phone.trim()) return;
    setStep("full");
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
  }, [fetchAddress]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      const result = await apiPost<{ uid: string }>("/api/v1/checkout/register", {
        name: form.name.trim(), email: form.email.trim().toLowerCase(), password: form.password,
        birth_date: form.birth_date, cpf: form.cpf.replace(/\D/g, ""), phone: form.phone.replace(/\D/g, ""),
        cep: form.cep.replace(/\D/g, ""), street: form.street.trim(), number: form.number.trim(),
        complement: form.complement.trim() || null, neighborhood: form.neighborhood.trim(),
        city: form.city.trim(), state: form.state.trim(),
        accepts_terms: form.accepts_terms, accepts_notifications: form.accepts_notifications,
      });
      router.push(`/${productSlug}/pagamento?uid=${result.uid}`);
    } catch (err) {
      if (err instanceof ApiError && err.code === "CONFLICT") {
        setError("Este email ja esta cadastrado. Tente fazer login ou use outro email.");
      } else {
        setError(err instanceof Error ? err.message : "Falha ao criar conta.");
      }
    } finally {
      setSaving(false);
    }
  }

  const pwStr = form.password.length === 0 ? 0 : form.password.length < 6 ? 1 : form.password.length < 10 ? 2 : 3;
  const pwColors = ["", "bg-[var(--color-error)]", "bg-[var(--color-warning)]", "bg-[var(--color-primary)]"];
  const pwLabels = ["", "Fraca", "Media", "Forte"];

  /* ═══════ SUB-ETAPA 1a — Lead capture ═══════ */
  if (step === "lead") {
    return (
      <div className="animate-fade-up">
        <form onSubmit={handleLead} className="space-y-5">
          <h3 className="text-[18px] font-bold text-[var(--color-foreground)]">Informe seus dados</h3>

          <Field label="Nome completo">
            <input type="text" value={form.name} onChange={(e) => set("name", e.target.value)}
              className="input-field" placeholder="Seu nome completo" required autoFocus />
          </Field>

          <Field label="E-mail">
            <input type="email" value={form.email} onChange={(e) => set("email", e.target.value)}
              className="input-field" placeholder="seu@email.com" required />
          </Field>

          <Field label="Celular">
            <input type="text" value={form.phone} onChange={(e) => set("phone", maskPhone(e.target.value))}
              className="input-field" placeholder="(00) 0 0000-0000" required inputMode="numeric" />
          </Field>

          <button type="submit" className="cta-primary"
            disabled={!form.name.trim() || !form.email.trim() || !form.phone.trim()}>
            Continuar <ArrowRight className="size-[18px]" />
          </button>
        </form>

        <div className="mt-8">
          <SecurityBadges />
        </div>

        {/* Payment info */}
        <div className="mt-6 space-y-3 border-t border-[var(--color-border)] pt-6">
          <p className="text-[13px] font-semibold text-[var(--color-foreground)]">
            Informacoes sobre os metodos de pagamento
          </p>
          <p className="text-[12px] text-[var(--color-muted-foreground)]">
            Nao encontrou a forma como gostaria de pagar? Converse com a gente!
            <br />Ligue <strong className="text-[var(--color-foreground)]">4003-207</strong> para falarmos sobre as opcoes
          </p>
          <div className="space-y-1.5 text-[12px] text-[var(--color-muted-foreground)]">
            <p className="flex items-center gap-2"><span className="text-[var(--color-primary)]">✓</span> Aprenda online em qualquer lugar</p>
            <p className="flex items-center gap-2"><span className="text-[var(--color-primary)]">✓</span> Melhor custo beneficio</p>
            <p className="flex items-center gap-2"><span className="text-[var(--color-primary)]">✓</span> Teste sem compromisso nos primeiros dias</p>
          </div>
        </div>
      </div>
    );
  }

  /* ═══════ SUB-ETAPA 1b — Full registration ═══════ */
  return (
    <div className="animate-fade-up">
      <form onSubmit={handleSubmit} className="space-y-7">
        <h3 className="text-[18px] font-bold text-[var(--color-foreground)]">Crie sua conta</h3>

        {error && (
          <div className="flex items-start gap-2.5 rounded-[10px] border border-[var(--color-error)]/20 bg-[var(--color-error)]/5 px-4 py-3 text-[13px] text-[var(--color-error)]">
            <AlertCircle className="mt-0.5 size-4 shrink-0" /> {error}
          </div>
        )}

        {/* Section 1 */}
        <div className="stagger-children space-y-4">
          <p className="section-label">1. Informacoes essenciais</p>

          <Field label="Nome completo">
            <input type="text" value={form.name} onChange={(e) => set("name", e.target.value)}
              className="input-field" placeholder="Ex: Carlos Alberto de Oliveira" required />
          </Field>

          <Field label="Data de nascimento">
            <input type="date" value={form.birth_date} onChange={(e) => set("birth_date", e.target.value)}
              className="input-field" required />
          </Field>

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="CPF">
              <input type="text" value={form.cpf} onChange={(e) => set("cpf", maskCpf(e.target.value))}
                className="input-field" placeholder="000.000.000-00" required inputMode="numeric" />
            </Field>
            <Field label="Celular">
              <input type="text" value={form.phone} onChange={(e) => set("phone", maskPhone(e.target.value))}
                className="input-field" placeholder="(00) 0 0000-0000" required inputMode="numeric" />
            </Field>
          </div>

          <Field label="E-mail">
            <input type="email" value={form.email} onChange={(e) => set("email", e.target.value)}
              className="input-field" placeholder="seu@email.com" required />
          </Field>

          <Field label="Senha">
            <input type="password" value={form.password} onChange={(e) => set("password", e.target.value)}
              className="input-field" required minLength={8} />
            {form.password.length > 0 && (
              <div className="mt-2 flex items-center gap-2">
                <div className="flex h-[4px] flex-1 gap-[3px]">
                  {[1, 2, 3].map((i) => (
                    <div key={i} className={`h-full flex-1 rounded-full transition-colors ${i <= pwStr ? pwColors[pwStr] : "bg-[var(--color-border)]"}`} />
                  ))}
                </div>
                <span className="text-[11px] text-[var(--color-muted-foreground)]">{pwLabels[pwStr]}</span>
              </div>
            )}
          </Field>
        </div>

        {/* Section 2 */}
        <div className="stagger-children space-y-4">
          <p className="section-label">2. Endereco</p>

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

        {/* Checkboxes */}
        <div className="space-y-3 border-t border-[var(--color-border)] pt-5">
          <label className="flex items-start gap-3 text-[13px]">
            <input type="checkbox" checked={form.accepts_terms} onChange={(e) => set("accepts_terms", e.target.checked)}
              className="checkbox-custom" required />
            <span className="text-[var(--color-muted-foreground)]">
              Li e concordo com os <strong className="cursor-pointer text-[var(--color-primary)] underline">Termos de Uso</strong> e a <strong className="cursor-pointer text-[var(--color-primary)] underline">Politica de Privacidade</strong>
            </span>
          </label>
          <label className="flex items-start gap-3 text-[13px]">
            <input type="checkbox" checked={form.accepts_notifications} onChange={(e) => set("accepts_notifications", e.target.checked)}
              className="checkbox-custom" />
            <span className="text-[var(--color-muted-foreground)]">
              Aceito receber notificacoes via SMS, WhatsApp e Telegram
            </span>
          </label>
        </div>

        {/* CTA */}
        <button type="submit" className="cta-primary" disabled={saving || !form.accepts_terms}>
          {saving && <Loader2 className="size-[18px] animate-spin" />}
          Criar minha conta e continuar
        </button>

        <p className="text-center text-[13px] text-[var(--color-muted-foreground)]">
          Ja possui uma conta?{" "}
          <button type="button" className="font-semibold text-[var(--color-primary)] underline underline-offset-2">Fazer login</button>
        </p>

        <SecurityBadges />

        {/* Payment info */}
        <div className="space-y-3 border-t border-[var(--color-border)] pt-5">
          <p className="text-[13px] font-semibold text-[var(--color-foreground)]">Informacoes sobre os metodos de pagamento</p>
          <p className="text-[12px] text-[var(--color-muted-foreground)]">
            Nao encontrou a forma como gostaria de pagar? Converse com a gente!
            <br />Ligue <strong className="text-[var(--color-foreground)]">4003-207</strong> para falarmos sobre as opcoes
          </p>
          <div className="space-y-1.5 text-[12px] text-[var(--color-muted-foreground)]">
            <p className="flex items-center gap-2"><span className="text-[var(--color-primary)]">✓</span> Aprenda online em qualquer lugar</p>
            <p className="flex items-center gap-2"><span className="text-[var(--color-primary)]">✓</span> Melhor custo beneficio</p>
            <p className="flex items-center gap-2"><span className="text-[var(--color-primary)]">✓</span> Teste sem compromisso nos primeiros dias</p>
          </div>
        </div>

        <p className="text-center text-[10px] text-[var(--color-muted-foreground)]/30">
          Este site e protegido pelo reCAPTCHA e a Politica de Privacidade e os Termos de Servico do Google se aplicam.
        </p>
      </form>
    </div>
  );
}
