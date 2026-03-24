"use client";

import { useState } from "react";
import { AlertCircle, CreditCard, Loader2, QrCode } from "lucide-react";

import { ApiError, apiPost } from "@/lib/api-client";
import { cn } from "@/lib/utils";
import { StripeProvider } from "@/components/StripeProvider";
import { PixPayment } from "@/components/PixPayment";
import { CardPayment } from "@/components/CardPayment";
import type { Product } from "@/types/product";

type PaymentFormProps = {
  product: Product;
  userUid: string;
};

type PaymentIntentResult = {
  client_secret: string;
  payment_intent_id: string;
  amount_cents: number;
  payment_method: string;
  order_id: string;
};

type PaymentMethod = "pix" | "card";

const TABS: { key: PaymentMethod; label: string; icon: typeof QrCode }[] = [
  { key: "pix", label: "Pix", icon: QrCode },
  { key: "card", label: "Cartao de Credito", icon: CreditCard },
];

export function PaymentForm({ product, userUid }: PaymentFormProps) {
  const [activeTab, setActiveTab] = useState<PaymentMethod>("card");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [intentData, setIntentData] = useState<PaymentIntentResult | null>(null);
  const [intentMethod, setIntentMethod] = useState<PaymentMethod | null>(null);

  async function createIntent(method: PaymentMethod) {
    setLoading(true);
    setError(null);
    setIntentData(null);

    try {
      const result = await apiPost<PaymentIntentResult>("/api/v1/checkout/create-payment-intent", {
        user_uid: userUid,
        product_slug: product.slug,
        payment_method: method,
        installments: method === "card" ? 12 : 1,
      });
      setIntentData(result);
      setIntentMethod(method);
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
    // Create new intent when switching tabs
    void createIntent(method);
  }

  // Auto-create intent on first render
  if (!intentData && !loading && !error) {
    void createIntent(activeTab);
  }

  return (
    <div className="space-y-6">
      <h3 className="text-xl font-bold text-foreground">Escolha a forma de pagamento</h3>

      {/* Tabs */}
      <div className="flex gap-2 rounded-lg bg-muted/50 p-1">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => handleTabChange(tab.key)}
            className={cn(
              "flex flex-1 items-center justify-center gap-2 rounded-md py-2.5 text-sm font-medium transition-all",
              activeTab === tab.key
                ? "bg-white text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground",
            )}
          >
            <tab.icon className="size-4" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Error */}
      {error && (
        <div className="flex items-start gap-2 rounded-lg border border-error/20 bg-error/5 px-4 py-3 text-sm text-error">
          <AlertCircle className="mt-0.5 size-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="size-8 animate-spin text-primary" />
        </div>
      )}

      {/* Payment content */}
      {intentData && intentData.client_secret && !loading && (
        <StripeProvider clientSecret={intentData.client_secret}>
          {intentMethod === "pix" ? (
            <PixPayment
              orderId={intentData.order_id}
              productSlug={product.slug}
            />
          ) : (
            <CardPayment
              orderId={intentData.order_id}
              productSlug={product.slug}
              priceCashCents={product.price_cash_cents}
              priceInstallmentTotalCents={product.price_installment_total_cents}
              installments={product.installments}
            />
          )}
        </StripeProvider>
      )}
    </div>
  );
}
