"use client";

import { useEffect, useState } from "react";
import { AlertCircle, CreditCard, Loader2, QrCode } from "lucide-react";

import { ApiError, apiGet, apiPost } from "@/lib/api-client";
import { PixPayment } from "@/components/PixPayment";
import { CardPayment } from "@/components/CardPayment";
import { ProfileCompletionForm, type UserProfile } from "@/components/ProfileCompletionForm";
import type { Product } from "@/types/product";

type PaymentFormProps = {
  product: Product;
  userUid: string;
};

type OrderResult = {
  order_id: string;
  status: string;
  amount_cents: number;
  payment_method: string;
  installments: number;
  pix_qr_code?: string;
  pix_qr_code_url?: string;
  pix_expires_at?: string;
};

type PaymentMethod = "pix" | "credit_card";

const TABS: { key: PaymentMethod; label: string; icon: typeof QrCode }[] = [
  { key: "pix", label: "Pix", icon: QrCode },
  { key: "credit_card", label: "Cartao de Credito", icon: CreditCard },
];

export function PaymentForm({ product, userUid }: PaymentFormProps) {
  const [activeTab, setActiveTab] = useState<PaymentMethod>("credit_card");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [orderData, setOrderData] = useState<OrderResult | null>(null);
  const [orderMethod, setOrderMethod] = useState<PaymentMethod | null>(null);

  // Profile completion state
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [profileLoading, setProfileLoading] = useState(true);
  const [profileComplete, setProfileComplete] = useState(false);

  useEffect(() => {
    apiGet<UserProfile>(`/api/v1/checkout/user-profile/${userUid}`)
      .then((data) => {
        setProfile(data);
        setProfileComplete(data.profile_complete);
      })
      .catch(() => {
        // If fetch fails, assume complete and let create-order handle errors
        setProfileComplete(true);
      })
      .finally(() => setProfileLoading(false));
  }, [userUid]);

  async function createOrder(method: PaymentMethod, cardHash?: string, installments?: number) {
    setLoading(true);
    setError(null);
    setOrderData(null);

    try {
      const result = await apiPost<OrderResult>("/api/v1/checkout/create-order", {
        user_uid: userUid,
        product_slug: product.slug,
        payment_method: method,
        installments: installments ?? 1,
        ...(cardHash ? { card_hash: cardHash } : {}),
      });
      setOrderData(result);
      setOrderMethod(method);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Erro ao iniciar pagamento. Tente novamente.");
      }
    } finally {
      setLoading(false);
    }
  }

  function handleTabChange(method: PaymentMethod) {
    setActiveTab(method);
    setError(null);
    setOrderData(null);
    setOrderMethod(null);
  }

  if (profileLoading) {
    return (
      <div className="flex items-center justify-center py-16">
        <div className="flex flex-col items-center gap-3">
          <Loader2 className="size-8 animate-spin text-[var(--color-primary)]" />
          <p className="text-[13px] text-[var(--color-muted-foreground)]">Carregando seus dados...</p>
        </div>
      </div>
    );
  }

  if (!profileComplete && profile) {
    return (
      <ProfileCompletionForm
        profile={profile}
        onComplete={() => setProfileComplete(true)}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-[20px] font-bold tracking-tight text-[var(--color-foreground)]">Forma de pagamento</h3>
        <p className="mt-1 text-[13px] text-[var(--color-muted-foreground)]">Escolha como deseja pagar sua assinatura.</p>
      </div>

      {/* Tabs */}
      <div className="flex gap-1.5 rounded-xl bg-[var(--color-muted)] p-1.5">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => handleTabChange(tab.key)}
            className={`payment-tab ${activeTab === tab.key ? "active" : ""}`}
          >
            <tab.icon className="size-[18px]" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Error */}
      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-[var(--color-error)]/15 bg-[var(--color-error)]/[0.04] px-4 py-3.5 text-[13px] leading-snug text-[var(--color-error)]">
          <AlertCircle className="mt-0.5 size-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="flex items-center justify-center py-12">
          <div className="flex flex-col items-center gap-3">
            <Loader2 className="size-8 animate-spin text-[var(--color-primary)]" />
            <p className="text-[13px] text-[var(--color-muted-foreground)]">Processando...</p>
          </div>
        </div>
      )}

      {/* Pix: disclaimer + button, then QR code after generation */}
      {activeTab === "pix" && !orderData && !loading && (
        <div className="space-y-4">
          <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-muted)]/50 px-4 py-3.5 text-[13px] leading-relaxed text-[var(--color-muted-foreground)]">
            <p>Ao gerar o pagamento via Pix, um QR code sera criado com validade de <strong className="font-semibold text-[var(--color-foreground)]">30 minutos</strong>.</p>
            <p className="mt-1.5">Voce podera escanear o QR code ou copiar o codigo Pix para pagar pelo app do seu banco.</p>
          </div>
          <button
            type="button"
            onClick={() => void createOrder("pix")}
            className="cta-primary"
          >
            <QrCode className="size-5" />
            Gerar pagamento com Pix
          </button>
        </div>
      )}

      {activeTab === "pix" && orderData && !loading && (
        <PixPayment
          orderId={orderData.order_id}
          productSlug={product.slug}
          pixQrCode={orderData.pix_qr_code}
          pixQrCodeUrl={orderData.pix_qr_code_url}
        />
      )}

      {/* Card content — renders form, creates order on submit */}
      {activeTab === "credit_card" && !loading && (
        <CardPayment
          productSlug={product.slug}
          priceCashCents={product.price_cash_cents}
          priceInstallmentTotalCents={product.price_installment_total_cents}
          installments={product.installments}
          onSubmit={async (cardHash, installments) => {
            await createOrder("credit_card", cardHash, installments);
          }}
          orderData={orderData}
        />
      )}
    </div>
  );
}
