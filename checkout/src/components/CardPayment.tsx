"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { CreditCard, Loader2, Lock } from "lucide-react";

import { fmtBRL } from "@/lib/utils";
import { PAGARME_ENCRYPTION_KEY } from "@/lib/pagarme";

type CardPaymentProps = {
  productSlug: string;
  priceCashCents: number;
  priceInstallmentTotalCents: number;
  installments: number;
  onSubmit: (cardHash: string, installments: number) => Promise<void>;
  orderData: { order_id: string } | null;
};

export function CardPayment({
  productSlug,
  priceCashCents,
  priceInstallmentTotalCents,
  installments,
  onSubmit,
  orderData,
}: CardPaymentProps) {
  const router = useRouter();
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedInstallments, setSelectedInstallments] = useState<1 | 12>(1);

  // Card form state
  const [cardNumber, setCardNumber] = useState("");
  const [cardName, setCardName] = useState("");
  const [cardExpiry, setCardExpiry] = useState("");
  const [cardCvv, setCardCvv] = useState("");

  const installmentValue = installments > 0
    ? Math.round(priceInstallmentTotalCents / installments)
    : priceCashCents;

  async function tokenizeCard(): Promise<string> {
    const expParts = cardExpiry.split("/");
    const expYear = expParts[1]?.length === 2 ? `20${expParts[1]}` : expParts[1];

    // Tokenize directly with Pagar.me API — card data never touches our backend
    const res = await fetch(`https://api.pagar.me/core/v5/tokens?appId=${PAGARME_ENCRYPTION_KEY}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        type: "card",
        card: {
          number: cardNumber.replace(/\s/g, ""),
          holder_name: cardName,
          exp_month: Number(expParts[0]),
          exp_year: Number(expYear),
          cvv: cardCvv,
        },
      }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.message || "Erro ao tokenizar cartao");
    }

    const data = await res.json();
    return data.id; // token ID — expires in 60s, single-use
  }

  async function handleSubmit() {
    if (!cardNumber || !cardName || !cardExpiry || !cardCvv) {
      setError("Preencha todos os campos do cartao");
      return;
    }

    setProcessing(true);
    setError(null);

    try {
      // Step 1: Tokenize card directly with Pagar.me (PCI compliant)
      const cardToken = await tokenizeCard();

      // Step 2: Send only the token to our backend
      await onSubmit(cardToken, selectedInstallments);

      // If orderData is set after onSubmit, redirect
      if (orderData) {
        router.push(`/${productSlug}/confirmacao?order=${orderData.order_id}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao processar pagamento. Tente novamente.");
    } finally {
      setProcessing(false);
    }
  }

  // If order was created successfully, redirect
  useEffect(() => {
    if (orderData && !processing && !error) {
      router.push(`/${productSlug}/confirmacao?order=${orderData.order_id}`);
    }
  }, [orderData, processing, error, productSlug, router]);

  return (
    <div className="space-y-6">
      {/* Installment selection */}
      <div className="space-y-3">
        <p className="text-[13px] font-semibold text-[var(--color-foreground)]">Parcelas</p>
        <div className="grid gap-2.5 sm:grid-cols-2">
          <label className={`installment-card ${selectedInstallments === 1 ? "selected" : ""}`}>
            <input
              type="radio"
              name="installments"
              checked={selectedInstallments === 1}
              onChange={() => setSelectedInstallments(1)}
              className="sr-only"
            />
            <div className={`flex size-5 shrink-0 items-center justify-center rounded-full border-2 transition-colors ${selectedInstallments === 1 ? "border-[var(--color-primary)] bg-[var(--color-primary)]" : "border-[var(--color-border)]"}`}>
              {selectedInstallments === 1 && <div className="size-2 rounded-full bg-white" />}
            </div>
            <div>
              <p className="text-[14px] font-semibold text-[var(--color-foreground)]">1x de {fmtBRL(priceCashCents)}</p>
              <p className="text-[12px] text-[var(--color-muted-foreground)]">A vista com desconto</p>
            </div>
          </label>

          {installments > 1 && (
            <label className={`installment-card ${selectedInstallments === 12 ? "selected" : ""}`}>
              <input
                type="radio"
                name="installments"
                checked={selectedInstallments === 12}
                onChange={() => setSelectedInstallments(12)}
                className="sr-only"
              />
              <div className={`flex size-5 shrink-0 items-center justify-center rounded-full border-2 transition-colors ${selectedInstallments === 12 ? "border-[var(--color-primary)] bg-[var(--color-primary)]" : "border-[var(--color-border)]"}`}>
                {selectedInstallments === 12 && <div className="size-2 rounded-full bg-white" />}
              </div>
              <div>
                <p className="text-[14px] font-semibold text-[var(--color-foreground)]">{installments}x de {fmtBRL(installmentValue)}</p>
                <p className="text-[12px] text-[var(--color-muted-foreground)]">
                  Total: {fmtBRL(priceInstallmentTotalCents)}
                </p>
              </div>
            </label>
          )}
        </div>
      </div>

      {/* Card form */}
      <div className="space-y-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-muted)]/30 p-5">
        <div className="mb-1 flex items-center gap-2">
          <CreditCard className="size-4 text-[var(--color-muted-foreground)]" />
          <span className="text-[12px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">Dados do cartao</span>
        </div>

        <div>
          <label className="mb-1.5 block text-[12px] font-medium text-[var(--color-muted-foreground)]">Numero do cartao</label>
          <input
            type="text"
            inputMode="numeric"
            maxLength={19}
            placeholder="0000 0000 0000 0000"
            value={cardNumber}
            onChange={(e) => {
              const v = e.target.value.replace(/\D/g, "").replace(/(.{4})/g, "$1 ").trim();
              setCardNumber(v);
            }}
            className="card-input"
          />
        </div>

        <div>
          <label className="mb-1.5 block text-[12px] font-medium text-[var(--color-muted-foreground)]">Nome no cartao</label>
          <input
            type="text"
            placeholder="Como impresso no cartao"
            value={cardName}
            onChange={(e) => setCardName(e.target.value.toUpperCase())}
            className="card-input"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="mb-1.5 block text-[12px] font-medium text-[var(--color-muted-foreground)]">Validade</label>
            <input
              type="text"
              inputMode="numeric"
              maxLength={5}
              placeholder="MM/AA"
              value={cardExpiry}
              onChange={(e) => {
                let v = e.target.value.replace(/\D/g, "");
                if (v.length >= 2) v = v.slice(0, 2) + "/" + v.slice(2);
                setCardExpiry(v.slice(0, 5));
              }}
              className="card-input"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-[12px] font-medium text-[var(--color-muted-foreground)]">CVV</label>
            <input
              type="text"
              inputMode="numeric"
              maxLength={4}
              placeholder="000"
              value={cardCvv}
              onChange={(e) => setCardCvv(e.target.value.replace(/\D/g, ""))}
              className="card-input"
            />
          </div>
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-[var(--color-error)]/15 bg-[var(--color-error)]/[0.04] px-4 py-3.5 text-[13px] leading-snug text-[var(--color-error)]">
          <span>{error}</span>
        </div>
      )}

      {/* CTA */}
      <button
        type="button"
        onClick={handleSubmit}
        disabled={processing}
        className="cta-primary"
      >
        {processing ? (
          <Loader2 className="size-5 animate-spin" />
        ) : (
          <Lock className="size-[16px]" />
        )}
        {processing ? "Processando pagamento..." : "Finalizar pagamento"}
      </button>

      {/* Trust line */}
      <div className="flex items-center justify-center gap-1.5 text-[11px] text-[var(--color-muted-foreground)]">
        <Lock className="size-3" />
        <span>Pagamento seguro e criptografado</span>
      </div>
    </div>
  );
}
