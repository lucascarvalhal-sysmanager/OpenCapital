"use client";

import { FormEvent, useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, ArrowRight, Loader2, UserPlus } from "lucide-react";

import { ApiError, apiPost } from "@/lib/api-client";
import { useViaCep } from "@/hooks/use-viacep";
import { Button } from "@/components/ui/button";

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

function InputField({
  label,
  required,
  children,
}: {
  label: string;
  required?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div>
      <label className="mb-1.5 block text-sm font-medium text-foreground">
        {label} {required && <span className="text-error">*</span>}
      </label>
      {children}
    </div>
  );
}

const inputClass =
  "w-full rounded-lg border border-border bg-white px-3 py-2.5 text-base text-foreground placeholder:text-muted-foreground/50 outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary";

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
      <form onSubmit={handleLeadContinue} className="space-y-6">
        <div>
          <h3 className="text-xl font-bold text-foreground">Informe seus dados</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            Preencha para continuar com a compra.
          </p>
        </div>

        <div className="space-y-4">
          <InputField label="Nome completo" required>
            <input
              type="text"
              value={form.name}
              onChange={(e) => updateField("name", e.target.value)}
              className={inputClass}
              placeholder="Seu nome completo"
              required
              autoFocus
            />
          </InputField>

          <InputField label="E-mail" required>
            <input
              type="email"
              value={form.email}
              onChange={(e) => updateField("email", e.target.value)}
              className={inputClass}
              placeholder="seu@email.com"
              required
            />
          </InputField>

          <InputField label="Celular" required>
            <input
              type="text"
              value={form.phone}
              onChange={(e) => updateField("phone", maskPhone(e.target.value))}
              className={inputClass}
              placeholder="(00) 0 0000-0000"
              required
              inputMode="numeric"
            />
          </InputField>
        </div>

        <Button
          type="submit"
          size="lg"
          disabled={!form.name.trim() || !form.email.trim() || !form.phone.trim()}
          className="w-full gap-2"
        >
          Continuar
          <ArrowRight className="size-5" />
        </Button>
      </form>
    );
  }

  /* ─── Sub-etapa 1b: Formulario completo ─── */
  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div>
        <h3 className="text-xl font-bold text-foreground">Crie sua conta</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          Complete seus dados para finalizar o cadastro.
        </p>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-lg border border-error/20 bg-error/5 px-4 py-3 text-sm text-error">
          <AlertCircle className="mt-0.5 size-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Dados pessoais — nome, email, telefone ja preenchidos */}
      <div className="space-y-4">
        <p className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
          Dados pessoais
        </p>

        <InputField label="Nome completo" required>
          <input
            type="text"
            value={form.name}
            onChange={(e) => updateField("name", e.target.value)}
            className={inputClass}
            placeholder="Seu nome completo"
            required
          />
        </InputField>

        <div className="grid gap-4 sm:grid-cols-2">
          <InputField label="E-mail" required>
            <input
              type="email"
              value={form.email}
              onChange={(e) => updateField("email", e.target.value)}
              className={inputClass}
              placeholder="seu@email.com"
              required
            />
          </InputField>

          <InputField label="Celular" required>
            <input
              type="text"
              value={form.phone}
              onChange={(e) => updateField("phone", maskPhone(e.target.value))}
              className={inputClass}
              placeholder="(00) 0 0000-0000"
              required
              inputMode="numeric"
            />
          </InputField>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <InputField label="Senha" required>
            <input
              type="password"
              value={form.password}
              onChange={(e) => updateField("password", e.target.value)}
              className={inputClass}
              placeholder="Minimo 8 caracteres"
              required
              minLength={8}
            />
            {form.password.length > 0 && (
              <div className="mt-1.5 flex items-center gap-2">
                <div className="flex h-1 flex-1 gap-1">
                  {[1, 2, 3].map((i) => (
                    <div
                      key={i}
                      className={`h-full flex-1 rounded-full ${i <= passwordStrength ? strengthColors[passwordStrength] : "bg-border"}`}
                    />
                  ))}
                </div>
                <span className="text-xs text-muted-foreground">{strengthLabels[passwordStrength]}</span>
              </div>
            )}
          </InputField>

          <InputField label="Data de nascimento" required>
            <input
              type="date"
              value={form.birth_date}
              onChange={(e) => updateField("birth_date", e.target.value)}
              className={inputClass}
              required
            />
          </InputField>
        </div>

        <InputField label="CPF" required>
          <input
            type="text"
            value={form.cpf}
            onChange={(e) => updateField("cpf", maskCpf(e.target.value))}
            className={inputClass}
            placeholder="000.000.000-00"
            required
            inputMode="numeric"
          />
        </InputField>
      </div>

      {/* Endereco */}
      <div className="space-y-4">
        <p className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
          Endereco
        </p>

        <div className="grid gap-4 sm:grid-cols-3">
          <InputField label="CEP" required>
            <div className="relative">
              <input
                type="text"
                value={form.cep}
                onChange={(e) => handleCepChange(e.target.value)}
                className={inputClass}
                placeholder="00000-000"
                required
                inputMode="numeric"
              />
              {cepLoading && (
                <Loader2 className="absolute right-3 top-3 size-4 animate-spin text-muted-foreground" />
              )}
            </div>
            {cepError && <p className="mt-1 text-xs text-error">{cepError}</p>}
          </InputField>

          <div className="sm:col-span-2">
            <InputField label="Rua" required>
              <input
                type="text"
                value={form.street}
                onChange={(e) => updateField("street", e.target.value)}
                className={inputClass}
                placeholder="Rua, Av, etc."
                required
              />
            </InputField>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <InputField label="Numero" required>
            <input
              type="text"
              value={form.number}
              onChange={(e) => updateField("number", e.target.value)}
              className={inputClass}
              placeholder="123"
              required
            />
          </InputField>

          <InputField label="Complemento">
            <input
              type="text"
              value={form.complement}
              onChange={(e) => updateField("complement", e.target.value)}
              className={inputClass}
              placeholder="Apto, sala, etc."
            />
          </InputField>

          <InputField label="Bairro" required>
            <input
              type="text"
              value={form.neighborhood}
              onChange={(e) => updateField("neighborhood", e.target.value)}
              className={inputClass}
              placeholder="Bairro"
              required
            />
          </InputField>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <InputField label="Cidade" required>
            <input
              type="text"
              value={form.city}
              onChange={(e) => updateField("city", e.target.value)}
              className={`${inputClass} bg-muted/30`}
              placeholder="Cidade"
              required
              readOnly={!!form.city && form.cep.replace(/\D/g, "").length === 8}
            />
          </InputField>

          <InputField label="Estado" required>
            <input
              type="text"
              value={form.state}
              onChange={(e) => updateField("state", e.target.value)}
              className={`${inputClass} bg-muted/30`}
              placeholder="UF"
              required
              readOnly={!!form.state && form.cep.replace(/\D/g, "").length === 8}
            />
          </InputField>
        </div>
      </div>

      {/* Aceites */}
      <div className="space-y-3">
        <label className="flex items-start gap-3 text-sm">
          <input
            type="checkbox"
            checked={form.accepts_terms}
            onChange={(e) => updateField("accepts_terms", e.target.checked)}
            className="mt-0.5 size-4 shrink-0 rounded border-border accent-primary"
            required
          />
          <span className="text-muted-foreground">
            Li e concordo com os{" "}
            <strong className="text-foreground underline">Termos de Uso</strong> e a{" "}
            <strong className="text-foreground underline">Politica de Privacidade</strong>{" "}
            <span className="text-error">*</span>
          </span>
        </label>

        <label className="flex items-start gap-3 text-sm">
          <input
            type="checkbox"
            checked={form.accepts_notifications}
            onChange={(e) => updateField("accepts_notifications", e.target.checked)}
            className="mt-0.5 size-4 shrink-0 rounded border-border accent-primary"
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
        ) : (
          <UserPlus className="size-5" />
        )}
        Criar minha conta e continuar
      </Button>

      {/* Back to lead step */}
      <button
        type="button"
        onClick={() => setStep("lead")}
        className="w-full text-center text-sm text-muted-foreground transition-colors hover:text-foreground"
      >
        Voltar
      </button>
    </form>
  );
}
