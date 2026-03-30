"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, ArrowRight, Loader2, ShieldCheck } from "lucide-react";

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

function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-[var(--color-error)]/15 bg-[var(--color-error)]/[0.04] px-4 py-3.5 text-[13px] leading-snug text-[var(--color-error)]">
      <AlertCircle className="mt-0.5 size-4 shrink-0" />
      <span>{message}</span>
    </div>
  );
}

export function RegistrationForm({ productSlug }: RegistrationFormProps) {
  const router = useRouter();
  const { loading: cepLoading, error: cepError, fetchAddress } = useViaCep();
  const [form, setForm] = useState<FormData>(INITIAL);
  const [step, setStep] = useState<"lead" | "full" | "login" | "verify">("lead");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [existingUid, setExistingUid] = useState<string | null>(null);
  const [loginPassword, setLoginPassword] = useState("");
  const [checkingEmail, setCheckingEmail] = useState(false);
  // 2FA state
  const [codeId, setCodeId] = useState<string | null>(null);
  const [verifyUid, setVerifyUid] = useState<string | null>(null);
  const [maskedEmail, setMaskedEmail] = useState<string>("");
  const [otpDigits, setOtpDigits] = useState<string[]>(["", "", "", "", ""]);
  const [resending, setResending] = useState(false);
  const [resendCooldown, setResendCooldown] = useState(0);

  function set<K extends keyof FormData>(k: K, v: FormData[K]) {
    setForm((p) => ({ ...p, [k]: v }));
  }

  async function checkEmail(email: string) {
    if (!email.trim() || !email.includes("@")) return;
    setCheckingEmail(true);
    try {
      const result = await apiPost<{ exists: boolean; uid?: string }>("/api/v1/checkout/check-email", { email: email.trim().toLowerCase() });
      if (result.exists && result.uid) {
        setExistingUid(result.uid);
        setStep("login");
        return;
      }
      setExistingUid(null);
    } catch {
      setExistingUid(null);
    } finally {
      setCheckingEmail(false);
    }
  }

  function handleLead(e: FormEvent) {
    e.preventDefault();
    if (!form.name.trim() || !form.email.trim() || !form.phone.trim()) return;
    setStep("full");
  }

  async function handleLogin(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      const result = await apiPost<{
        requires_2fa: boolean;
        code_id: string;
        uid: string;
        masked_email: string;
      }>("/api/v1/checkout/login", {
        email: form.email.trim().toLowerCase(),
        password: loginPassword,
      });
      if (result.requires_2fa) {
        setCodeId(result.code_id);
        setVerifyUid(result.uid);
        setMaskedEmail(result.masked_email);
        setOtpDigits(["", "", "", "", ""]);
        setResendCooldown(60);
        setStep("verify");
      } else {
        router.push(`/${productSlug}/pagamento?uid=${result.uid}`);
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.code === "NOT_FOUND" ? "Conta nao encontrada." : err.message);
      } else {
        setError("Falha ao fazer login. Verifique suas credenciais.");
      }
    } finally {
      setSaving(false);
    }
  }

  // Resend cooldown timer
  useEffect(() => {
    if (resendCooldown <= 0) return;
    const timer = setTimeout(() => setResendCooldown((c) => c - 1), 1000);
    return () => clearTimeout(timer);
  }, [resendCooldown]);

  const otpRefs = useRef<(HTMLInputElement | null)[]>([]);

  function handleOtpChange(index: number, value: string) {
    if (value && !/^\d$/.test(value)) return;
    const next = [...otpDigits];
    next[index] = value;
    setOtpDigits(next);
    if (value && index < 4) {
      otpRefs.current[index + 1]?.focus();
    }
  }

  function handleOtpKeyDown(index: number, e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Backspace" && !otpDigits[index] && index > 0) {
      otpRefs.current[index - 1]?.focus();
    }
  }

  function handleOtpPaste(e: React.ClipboardEvent) {
    const pasted = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 5);
    if (pasted.length === 5) {
      e.preventDefault();
      setOtpDigits(pasted.split(""));
      otpRefs.current[4]?.focus();
    }
  }

  async function handleVerifyCode(e: FormEvent) {
    e.preventDefault();
    const code = otpDigits.join("");
    if (code.length !== 5 || !codeId) return;
    setError(null);
    setSaving(true);
    try {
      const result = await apiPost<{
        verified?: boolean;
        uid?: string;
        exhausted?: boolean;
        new_code_id?: string;
      }>("/api/v1/checkout/verify-code", { code_id: codeId, code });
      if (result.verified && result.uid) {
        router.push(`/${productSlug}/pagamento?uid=${result.uid}`);
      } else if (result.exhausted && result.new_code_id) {
        setCodeId(result.new_code_id);
        setOtpDigits(["", "", "", "", ""]);
        setResendCooldown(60);
        setError("Tentativas esgotadas. Um novo codigo foi enviado.");
        otpRefs.current[0]?.focus();
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Falha ao verificar codigo.");
      }
      setOtpDigits(["", "", "", "", ""]);
      otpRefs.current[0]?.focus();
    } finally {
      setSaving(false);
    }
  }

  async function handleResendCode() {
    if (resendCooldown > 0 || !codeId) return;
    setResending(true);
    setError(null);
    try {
      const result = await apiPost<{ code_sent: boolean; code_id: string }>(
        "/api/v1/checkout/resend-code",
        { code_id: codeId }
      );
      setCodeId(result.code_id);
      setOtpDigits(["", "", "", "", ""]);
      setResendCooldown(60);
      otpRefs.current[0]?.focus();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Falha ao reenviar codigo.");
    } finally {
      setResending(false);
    }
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
          <div>
            <h3 className="text-[20px] font-bold tracking-tight text-[var(--color-foreground)]">Informe seus dados</h3>
            <p className="mt-1 text-[13px] text-[var(--color-muted-foreground)]">Comece informando seu e-mail para verificarmos seu cadastro.</p>
          </div>

          <Field label="E-mail">
            <div className="relative">
              <input type="email" value={form.email}
                onChange={(e) => { set("email", e.target.value); setExistingUid(null); }}
                onBlur={(e) => checkEmail(e.target.value)}
                className="input-field" placeholder="seu@email.com" required autoFocus />
              {checkingEmail && <Loader2 className="absolute right-3 top-3.5 size-4 animate-spin text-[var(--color-muted-foreground)]" />}
            </div>
          </Field>

          <Field label="Nome completo">
            <input type="text" value={form.name} onChange={(e) => set("name", e.target.value)}
              className="input-field" placeholder="Seu nome completo" required />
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
            Metodos de pagamento aceitos
          </p>
          <div className="space-y-2 text-[12px] text-[var(--color-muted-foreground)]">
            <p className="flex items-center gap-2.5"><span className="flex size-5 items-center justify-center rounded-full bg-[var(--color-primary-soft)] text-[10px] text-[var(--color-primary)]">&#10003;</span> Pix com desconto a vista</p>
            <p className="flex items-center gap-2.5"><span className="flex size-5 items-center justify-center rounded-full bg-[var(--color-primary-soft)] text-[10px] text-[var(--color-primary)]">&#10003;</span> Cartao de credito em ate 12x</p>
            <p className="flex items-center gap-2.5"><span className="flex size-5 items-center justify-center rounded-full bg-[var(--color-primary-soft)] text-[10px] text-[var(--color-primary)]">&#10003;</span> Ambiente 100% seguro e criptografado</p>
          </div>
        </div>
      </div>
    );
  }

  /* ═══════ SUB-ETAPA 1a-login — Login for existing users ═══════ */
  if (step === "login") {
    return (
      <div className="animate-fade-up">
        <form onSubmit={handleLogin} className="space-y-5">
          <div>
            <h3 className="text-[20px] font-bold tracking-tight text-[var(--color-foreground)]">Bem-vindo de volta!</h3>
            <p className="mt-1 text-[13px] text-[var(--color-muted-foreground)]">
              Identificamos uma conta com o email <strong className="font-semibold text-[var(--color-foreground)]">{form.email}</strong>. Insira sua senha para continuar.
            </p>
          </div>

          {error && <ErrorBanner message={error} />}

          <Field label="Senha">
            <input type="password" value={loginPassword} onChange={(e) => setLoginPassword(e.target.value)}
              className="input-field" required autoFocus placeholder="Sua senha" />
          </Field>

          <button type="submit" className="cta-primary" disabled={saving || !loginPassword}>
            {saving && <Loader2 className="size-[18px] animate-spin" />}
            Entrar e continuar <ArrowRight className="size-[18px]" />
          </button>

          <p className="text-center text-[13px] text-[var(--color-muted-foreground)]">
            Nao e voce?{" "}
            <button type="button" onClick={() => { setStep("lead"); setExistingUid(null); set("email", ""); }}
              className="font-semibold text-[var(--color-primary)] underline underline-offset-2 transition-colors hover:text-[var(--color-primary-hover)]">
              Usar outro email
            </button>
          </p>
        </form>

        <div className="mt-8"><SecurityBadges /></div>
      </div>
    );
  }

  /* ═══════ SUB-ETAPA 1a-verify — 2FA verification ═══════ */
  if (step === "verify") {
    const codeComplete = otpDigits.every((d) => d !== "");
    return (
      <div className="animate-fade-up">
        <form onSubmit={handleVerifyCode} className="space-y-6">
          <div className="flex items-start gap-4">
            <div className="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-[var(--color-primary-soft)]">
              <ShieldCheck className="size-6 text-[var(--color-primary)]" />
            </div>
            <div>
              <h3 className="text-[20px] font-bold tracking-tight text-[var(--color-foreground)]">Verificacao de seguranca</h3>
              <p className="mt-1 text-[13px] text-[var(--color-muted-foreground)]">
                Enviamos um codigo de 5 digitos para <strong className="font-semibold text-[var(--color-foreground)]">{maskedEmail}</strong>
              </p>
            </div>
          </div>

          {error && <ErrorBanner message={error} />}

          {/* OTP input */}
          <div className="flex justify-center gap-3" onPaste={handleOtpPaste}>
            {otpDigits.map((digit, i) => (
              <input
                key={i}
                ref={(el) => { otpRefs.current[i] = el; }}
                type="text"
                inputMode="numeric"
                maxLength={1}
                value={digit}
                onChange={(e) => handleOtpChange(i, e.target.value)}
                onKeyDown={(e) => handleOtpKeyDown(i, e)}
                autoFocus={i === 0}
                className={`otp-input ${digit ? "filled" : ""}`}
              />
            ))}
          </div>

          <button type="submit" className="cta-primary" disabled={saving || !codeComplete}>
            {saving && <Loader2 className="size-[18px] animate-spin" />}
            Verificar e continuar <ArrowRight className="size-[18px]" />
          </button>

          {/* Resend */}
          <div className="text-center text-[13px] text-[var(--color-muted-foreground)]">
            Nao recebeu o codigo?{" "}
            {resendCooldown > 0 ? (
              <span>Reenviar em <strong className="tabular-nums text-[var(--color-foreground)]">{resendCooldown}s</strong></span>
            ) : (
              <button type="button" onClick={handleResendCode} disabled={resending}
                className="font-semibold text-[var(--color-primary)] underline underline-offset-2 transition-colors hover:text-[var(--color-primary-hover)]">
                {resending ? "Reenviando..." : "Reenviar codigo"}
              </button>
            )}
          </div>

          <p className="text-center text-[13px] text-[var(--color-muted-foreground)]">
            <button type="button" onClick={() => { setStep("login"); setError(null); setOtpDigits(["", "", "", "", ""]); }}
              className="font-semibold text-[var(--color-primary)] underline underline-offset-2 transition-colors hover:text-[var(--color-primary-hover)]">
              Voltar para o login
            </button>
          </p>
        </form>

        <div className="mt-8"><SecurityBadges /></div>
      </div>
    );
  }

  /* ═══════ SUB-ETAPA 1b — Full registration ═══════ */
  return (
    <div className="animate-fade-up">
      <form onSubmit={handleSubmit} className="space-y-7">
        <div>
          <h3 className="text-[20px] font-bold tracking-tight text-[var(--color-foreground)]">Crie sua conta</h3>
          <p className="mt-1 text-[13px] text-[var(--color-muted-foreground)]">Preencha os dados abaixo para continuar com a compra.</p>
        </div>

        {error && <ErrorBanner message={error} />}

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
              <div className="mt-2.5 flex items-center gap-2.5">
                <div className="flex h-[4px] flex-1 gap-[3px]">
                  {[1, 2, 3].map((i) => (
                    <div key={i} className={`h-full flex-1 rounded-full transition-colors duration-300 ${i <= pwStr ? pwColors[pwStr] : "bg-[var(--color-border)]"}`} />
                  ))}
                </div>
                <span className="text-[11px] font-medium text-[var(--color-muted-foreground)]">{pwLabels[pwStr]}</span>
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
          <button type="button" onClick={() => setStep("login")}
            className="font-semibold text-[var(--color-primary)] underline underline-offset-2 transition-colors hover:text-[var(--color-primary-hover)]">Fazer login</button>
        </p>

        <SecurityBadges />

        <p className="text-center text-[10px] text-[var(--color-muted-foreground)]/40">
          Este site e protegido pelo reCAPTCHA e a Politica de Privacidade e os Termos de Servico do Google se aplicam.
        </p>
      </form>
    </div>
  );
}
