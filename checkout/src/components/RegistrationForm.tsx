"use client";

import { FormEvent, useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, ArrowRight, Loader2, Phone, UserPlus } from "lucide-react";

import { ApiError, apiPost } from "@/lib/api-client";
import { useViaCep } from "@/hooks/use-viacep";
import { Button } from "@/components/ui/button";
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

const INITIAL_FORM: FormData = {
  name: "",
  email: "",
  phone: "",
  password: "",
  birth_date: "",
  cpf: "",
  cep: "",
  street: "",
  number: "",
  complement: "",
  neighborhood: "",
  city: "",
  state: "",
  accepts_terms: false,
  accepts_notifications: false,
};

function maskCpf(value: string): string {
  const digits = value.replace(/\D/g, "").slice(0, 11);
  if (digits.length <= 3) return digits;
  if (digits.length <= 6) return `${digits.slice(0, 3)}.${digits.slice(3)}`;
  if (digits.length <= 9) return `${digits.slice(0, 3)}.${digits.slice(3, 6)}.${digits.slice(6)}`;
  return `${digits.slice(0, 3)}.${digits.slice(3, 6)}.${digits.slice(6, 9)}-${digits.slice(9)}`;
}

function maskPhone(value: string): string {
  const digits = value.replace(/\D/g, "").slice(0, 11);
  if (digits.length <= 2) return digits;
  if (digits.length <= 7) return `(${digits.slice(0, 2)}) ${digits.slice(2)}`;
  if (digits.length <= 11) return `(${digits.slice(0, 2)}) ${digits.slice(2, 3)} ${digits.slice(3, 7)}-${digits.slice(7)}`;
  return value;
}

function maskCep(value: string): string {
  const digits = value.replace(/\D/g, "").slice(0, 8);
  if (digits.length <= 5) return digits;
  return `${digits.slice(0, 5)}-${digits.slice(5)}`;
}

const inputClass =
  "w-full rounded-md border border-border bg-white px-3 py-2.5 text-[15px] text-foreground placeholder:text-muted-foreground/40 outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary/30";

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="mb-1 block text-[13px] font-medium text-foreground">{label}</label>
      {children}
    </div>
  );
}

export function RegistrationForm({ productSlug }: RegistrationFormProps) {
  const router = useRouter();
  const { loading: cepLoading, error: cepError, fetchAddress } = useViaCep();
  const [form, setForm] = useState<FormData>(INITIAL_FORM);
  const [step, setStep] = useState<"lead" | "full">("lead");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function updateField<K extends keyof FormData>(key: K, value: FormData[K]) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function handleLeadContinue(e: FormEvent) {
    e.preventDefault();
    if (!form.name.trim() || !form.email.trim() || !form.phone.trim()) return;
    setStep("full");
  }

  const handleCepChange = useCallback(
    async (raw: string) => {
      const masked = maskCep(raw);
      updateField("cep", masked);
      const digits = raw.replace(/\D/g, "");
      if (digits.length === 8) {
        const data = await fetchAddress(digits);
        if (data) {
          setForm((prev) => ({
            ...prev,
            street: data.logradouro,
            neighborhood: data.bairro,
            city: data.localidade,
            state: data.uf,
          }));
        }
      }
    },
    [fetchAddress],
  );

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      const payload = {
        name: form.name.trim(),
        email: form.email.trim().toLowerCase(),
        password: form.password,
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
        accepts_terms: form.accepts_terms,
        accepts_notifications: form.accepts_notifications,
      };
      const result = await apiPost<{ uid: string }>("/api/v1/checkout/register", payload);
      router.push(`/${productSlug}/pagamento?uid=${result.uid}`);
    } catch (err) {
      if (err instanceof ApiError && err.code === "CONFLICT") {
        setError("Este email ja esta cadastrado. Tente fazer login ou use outro email.");
      } else {
        setError(err instanceof Error ? err.message : "Falha ao criar conta. Tente novamente.");
      }
    } finally {
      setSaving(false);
    }
  }

  const passwordStrength =
    form.password.length === 0 ? 0 : form.password.length < 6 ? 1 : form.password.length < 10 ? 2 : 3;
  const strengthColors = ["", "bg-error", "bg-[#F59E0B]", "bg-primary"];
  const strengthLabels = ["", "Fraca", "Media", "Forte"];

  /* ─── Sub-etapa 1a: Lead capture (nome, email, telefone) ─── */
  if (step === "lead") {
    return (
      <div className="animate-fade-up space-y-8">
        <form onSubmit={handleLeadContinue} className="space-y-5">
          <h3 className="text-lg font-bold text-foreground">Informe seus dados</h3>

          <Field label="Nome completo">
            <input
              type="text"
              value={form.name}
              onChange={(e) => updateField("name", e.target.value)}
              className={inputClass}
              placeholder="Seu nome completo"
              required
              autoFocus
            />
          </Field>

          <Field label="E-mail">
            <input
              type="email"
              value={form.email}
              onChange={(e) => updateField("email", e.target.value)}
              className={inputClass}
              placeholder="seu@email.com"
              required
            />
          </Field>

          <Field label="Celular">
            <input
              type="text"
              value={form.phone}
              onChange={(e) => updateField("phone", maskPhone(e.target.value))}
              className={inputClass}
              placeholder="(00) 0 0000-0000"
              required
              inputMode="numeric"
            />
          </Field>

          <Button
            type="submit"
            size="lg"
            disabled={!form.name.trim() || !form.email.trim() || !form.phone.trim()}
            className="w-full"
          >
            Continuar
          </Button>

          <p className="text-center text-[11px] text-muted-foreground/50">
            Powered by <span className="font-semibold">TheOpenCapital</span>
          </p>
        </form>

        {/* Security badges */}
        <SecurityBadges />

        {/* Payment info section */}
        <div className="space-y-3 border-t border-border pt-6">
          <p className="text-sm font-semibold text-foreground">
            Informacoes sobre os metodos de pagamento
          </p>
          <p className="text-xs text-muted-foreground">
            Nao encontrou a forma como gostaria de pagar? Converse com a gente!
            <br />
            Ligue <strong className="text-foreground">4003-207</strong> para falarmos sobre as opcoes
          </p>
          <div className="space-y-1.5 text-xs text-muted-foreground">
            <p className="flex items-center gap-2">
              <span className="text-primary">✓</span> Aprenda online em qualquer lugar
            </p>
            <p className="flex items-center gap-2">
              <span className="text-primary">✓</span> Melhor custo beneficio
            </p>
            <p className="flex items-center gap-2">
              <span className="text-primary">✓</span> Teste sem compromisso nos primeiros dias
            </p>
          </div>
        </div>
      </div>
    );
  }

  /* ─── Sub-etapa 1b: Formulario completo "Crie sua conta" ─── */
  return (
    <div className="animate-fade-up">
      <form onSubmit={handleSubmit} className="space-y-6">
        <h3 className="text-lg font-bold text-foreground">Crie sua conta</h3>

        {error && (
          <div className="flex items-start gap-2 rounded-md border border-error/20 bg-error/5 px-3 py-2.5 text-sm text-error">
            <AlertCircle className="mt-0.5 size-4 shrink-0" />
            {error}
          </div>
        )}

        {/* Section 1: Essential info */}
        <div className="space-y-4">
          <p className="text-sm font-semibold text-foreground">1. Informacoes essenciais</p>

          <Field label="Nome completo">
            <input
              type="text"
              value={form.name}
              onChange={(e) => updateField("name", e.target.value)}
              className={inputClass}
              placeholder="Ex: Carlos Alberto de Oliveira"
              required
            />
          </Field>

          <Field label="Data de nascimento">
            <input
              type="text"
              value={form.birth_date}
              onChange={(e) => updateField("birth_date", e.target.value)}
              className={inputClass}
              placeholder="DD/MM/AAAA"
              required
            />
          </Field>

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="CPF">
              <input
                type="text"
                value={form.cpf}
                onChange={(e) => updateField("cpf", maskCpf(e.target.value))}
                className={inputClass}
                placeholder="Ex: 000.000.000-00"
                required
                inputMode="numeric"
              />
            </Field>

            <Field label="Celular">
              <input
                type="text"
                value={form.phone}
                onChange={(e) => updateField("phone", maskPhone(e.target.value))}
                className={inputClass}
                placeholder="Ex: (11) 9 0000-0000"
                required
                inputMode="numeric"
              />
            </Field>
          </div>

          <Field label="E-mail">
            <input
              type="email"
              value={form.email}
              onChange={(e) => updateField("email", e.target.value)}
              className={inputClass}
              placeholder="dados@dados.com"
              required
            />
          </Field>

          <Field label="Senha">
            <input
              type="password"
              value={form.password}
              onChange={(e) => updateField("password", e.target.value)}
              className={inputClass}
              placeholder=""
              required
              minLength={8}
            />
            {form.password.length > 0 && (
              <div className="mt-1.5 flex items-center gap-2">
                <div className="flex h-1 flex-1 gap-0.5">
                  {[1, 2, 3].map((i) => (
                    <div
                      key={i}
                      className={`h-full flex-1 rounded-full ${i <= passwordStrength ? strengthColors[passwordStrength] : "bg-border"}`}
                    />
                  ))}
                </div>
                <span className="text-[11px] text-muted-foreground">{strengthLabels[passwordStrength]}</span>
              </div>
            )}
          </Field>
        </div>

        {/* Section 2: Address */}
        <div className="space-y-4">
          <p className="text-sm font-semibold text-foreground">2. Endereco</p>

          <Field label="CEP">
            <div className="relative">
              <input
                type="text"
                value={form.cep}
                onChange={(e) => handleCepChange(e.target.value)}
                className={inputClass}
                placeholder=""
                required
                inputMode="numeric"
              />
              {cepLoading && (
                <Loader2 className="absolute right-3 top-3 size-4 animate-spin text-muted-foreground" />
              )}
            </div>
            {cepError && <p className="mt-1 text-xs text-error">{cepError}</p>}
          </Field>

          <div className="grid gap-4 sm:grid-cols-[1fr_120px]">
            <Field label="Endereco">
              <input
                type="text"
                value={form.street}
                onChange={(e) => updateField("street", e.target.value)}
                className={inputClass}
                required
              />
            </Field>

            <Field label="Numero">
              <input
                type="text"
                value={form.number}
                onChange={(e) => updateField("number", e.target.value)}
                className={inputClass}
                required
              />
            </Field>
          </div>

          <Field label="Complemento">
            <input
              type="text"
              value={form.complement}
              onChange={(e) => updateField("complement", e.target.value)}
              className={inputClass}
            />
          </Field>

          <Field label="Bairro">
            <input
              type="text"
              value={form.neighborhood}
              onChange={(e) => updateField("neighborhood", e.target.value)}
              className={inputClass}
              required
            />
          </Field>

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Cidade">
              <input
                type="text"
                value={form.city}
                onChange={(e) => updateField("city", e.target.value)}
                className={`${inputClass} ${form.city ? "bg-muted/50" : ""}`}
                required
                readOnly={!!form.city && form.cep.replace(/\D/g, "").length === 8}
              />
            </Field>

            <Field label="Estado">
              <input
                type="text"
                value={form.state}
                onChange={(e) => updateField("state", e.target.value)}
                className={`${inputClass} ${form.state ? "bg-muted/50" : ""}`}
                required
                readOnly={!!form.state && form.cep.replace(/\D/g, "").length === 8}
              />
            </Field>
          </div>
        </div>

        {/* Terms & notifications */}
        <div className="space-y-3 border-t border-border pt-4">
          <label className="flex items-start gap-2.5 text-[13px]">
            <input
              type="checkbox"
              checked={form.accepts_terms}
              onChange={(e) => updateField("accepts_terms", e.target.checked)}
              className="mt-0.5 size-4 shrink-0 rounded accent-primary"
              required
            />
            <span className="text-muted-foreground">
              Li e concordo com os{" "}
              <strong className="text-primary cursor-pointer underline">Termos de Uso</strong> e a{" "}
              <strong className="text-primary cursor-pointer underline">Politica de Privacidade</strong>
            </span>
          </label>

          <label className="flex items-start gap-2.5 text-[13px]">
            <input
              type="checkbox"
              checked={form.accepts_notifications}
              onChange={(e) => updateField("accepts_notifications", e.target.checked)}
              className="mt-0.5 size-4 shrink-0 rounded accent-primary"
            />
            <span className="text-muted-foreground">
              Aceito receber notificacoes via SMS, WhatsApp e Telegram
            </span>
          </label>
        </div>

        {/* CTA */}
        <Button
          type="submit"
          size="lg"
          disabled={saving || !form.accepts_terms}
          className="w-full gap-2"
        >
          {saving ? (
            <Loader2 className="size-5 animate-spin" />
          ) : null}
          Criar minha conta e continuar
        </Button>

        <p className="text-center text-[13px] text-muted-foreground">
          Ja possui uma conta?{" "}
          <button type="button" className="font-semibold text-primary underline">
            Fazer login
          </button>
        </p>

        {/* Security badges */}
        <SecurityBadges />

        {/* Payment info */}
        <div className="space-y-3 border-t border-border pt-5">
          <p className="text-sm font-semibold text-foreground">
            Informacoes sobre os metodos de pagamento
          </p>
          <p className="text-xs text-muted-foreground">
            Nao encontrou a forma como gostaria de pagar? Converse com a gente!
            <br />
            Ligue <strong className="text-foreground">4003-207</strong> para falarmos sobre as opcoes
          </p>
          <div className="space-y-1.5 text-xs text-muted-foreground">
            <p className="flex items-center gap-2">
              <span className="text-primary">✓</span> Aprenda online em qualquer lugar
            </p>
            <p className="flex items-center gap-2">
              <span className="text-primary">✓</span> Melhor custo beneficio
            </p>
            <p className="flex items-center gap-2">
              <span className="text-primary">✓</span> Teste sem compromisso nos primeiros dias
            </p>
          </div>
        </div>

        <p className="text-center text-[10px] text-muted-foreground/40">
          Este site e protegido pelo reCAPTCHA e a{" "}
          <span className="underline">Politica de Privacidade</span> e os{" "}
          <span className="underline">Termos de Servico</span> do Google se aplicam.
        </p>
      </form>
    </div>
  );
}
