"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { CreditCard, Loader2 } from "lucide-react";
import { PaymentElement, useElements, useStripe } from "@stripe/react-stripe-js";

import { Button } from "@/components/ui/button";
import { fmtBRL } from "@/lib/utils";

type CardPaymentProps = {
  orderId: string;
  productSlug: string;
  priceCashCents: number;
  priceInstallmentTotalCents: number;
  installments: number;
};

export function CardPayment({
  orderId,
  productSlug,
  priceCashCents,
  priceInstallmentTotalCents,
  installments,
}: CardPaymentProps) {
  const router = useRouter();
  const stripe = useStripe();
  const elements = useElements();
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedInstallments, setSelectedInstallments] = useState<1 | 12>(1);

  const installmentValue = installments > 0
    ? Math.round(priceInstallmentTotalCents / installments)
    : priceCashCents;

  async function handleSubmit() {
    if (!stripe || !elements) return;
    setProcessing(true);
    setError(null);

    const result = await stripe.confirmPayment({
      elements,
      confirmParams: {
        return_url: `${window.location.origin}/${productSlug}/confirmacao?order=${orderId}`,
      },
      redirect: "if_required",
    });

    if (result.error) {
      setError(result.error.message ?? "Erro ao processar pagamento");
      setProcessing(false);
    } else {
      router.push(`/${productSlug}/confirmacao?order=${orderId}`);
    }
  }

  return (
    <div className="space-y-6">
      {/* Installment selection */}
      <div className="space-y-3">
        <p className="text-sm font-medium text-foreground">Parcelas</p>
        <div className="grid gap-2 sm:grid-cols-2">
          <label
            className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 transition-colors ${
              selectedInstallments === 1
                ? "border-primary bg-primary/5"
                : "border-border hover:border-primary/30"
            }`}
          >
            <input
              type="radio"
              name="installments"
              checked={selectedInstallments === 1}
              onChange={() => setSelectedInstallments(1)}
              className="accent-primary"
            />
            <div>
              <p className="text-sm font-semibold">1x de {fmtBRL(priceCashCents)}</p>
              <p className="text-xs text-muted-foreground">A vista</p>
            </div>
          </label>

          {installments > 1 && (
            <label
              className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 transition-colors ${
                selectedInstallments === 12
                  ? "border-primary bg-primary/5"
                  : "border-border hover:border-primary/30"
              }`}
            >
              <input
                type="radio"
                name="installments"
                checked={selectedInstallments === 12}
                onChange={() => setSelectedInstallments(12)}
                className="accent-primary"
              />
              <div>
                <p className="text-sm font-semibold">{installments}x de {fmtBRL(installmentValue)}</p>
                <p className="text-xs text-muted-foreground">
                  Total: {fmtBRL(priceInstallmentTotalCents)}
                </p>
              </div>
            </label>
          )}
        </div>
      </div>

      {/* Stripe PaymentElement */}
      <div className="rounded-xl border border-border bg-white p-4">
        <PaymentElement
          options={{
            layout: "tabs",
            paymentMethodOrder: ["card"],
          }}
        />
      </div>

      {error && (
        <p className="text-center text-sm text-error">{error}</p>
      )}

      {/* CTA */}
      <Button
        onClick={handleSubmit}
        disabled={processing || !stripe}
        size="lg"
        className="w-full gap-2"
      >
        {processing ? (
          <Loader2 className="size-5 animate-spin" />
        ) : (
          <CreditCard className="size-5" />
        )}
        {processing ? "Processando pagamento..." : "Finalizar pagamento"}
      </Button>

      {/* Stripe trust badge */}
      <p className="text-center text-xs text-muted-foreground">
        Pagamento processado com seguranca pela Stripe
      </p>
    </div>
  );
}
