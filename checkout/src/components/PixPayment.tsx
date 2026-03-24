"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle, Clock, Copy } from "lucide-react";
import { useElements, useStripe } from "@stripe/react-stripe-js";
import { PaymentElement } from "@stripe/react-stripe-js";

import { ApiError, apiRequest } from "@/lib/api-client";
import { Button } from "@/components/ui/button";

type PixPaymentProps = {
  orderId: string;
  productSlug: string;
};

export function PixPayment({ orderId, productSlug }: PixPaymentProps) {
  const router = useRouter();
  const stripe = useStripe();
  const elements = useElements();
  const [confirming, setConfirming] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [secondsLeft, setSecondsLeft] = useState(30 * 60);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Countdown timer
  useEffect(() => {
    const timer = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  // Poll order status
  const pollStatus = useCallback(async () => {
    if (!orderId || confirmed) return;
    try {
      const order = await apiRequest<{ status: string }>(`/api/v1/checkout/order/${orderId}`);
      if (order.status === "paid") {
        setConfirmed(true);
        if (pollRef.current) clearInterval(pollRef.current);
        router.push(`/${productSlug}/confirmacao?order=${orderId}`);
      }
    } catch {
      // Silently retry
    }
  }, [orderId, confirmed, productSlug, router]);

  useEffect(() => {
    pollRef.current = setInterval(pollStatus, 5000);
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [pollStatus]);

  // Confirm payment via Stripe
  async function handleConfirm() {
    if (!stripe || !elements) return;
    setConfirming(true);
    setError(null);

    const result = await stripe.confirmPayment({
      elements,
      confirmParams: {
        return_url: `${window.location.origin}/${productSlug}/confirmacao?order=${orderId}`,
      },
      redirect: "if_required",
    });

    if (result.error) {
      setError(result.error.message ?? "Erro ao processar pagamento Pix");
      setConfirming(false);
    }
    // If no redirect needed, polling will catch the paid status
  }

  const minutes = Math.floor(secondsLeft / 60);
  const seconds = secondsLeft % 60;

  return (
    <div className="space-y-6">
      <div className="text-center">
        <p className="text-sm text-muted-foreground">
          Escaneie o QR code ou copie o codigo Pix no app do seu banco
        </p>
      </div>

      {/* Stripe PaymentElement handles Pix QR rendering */}
      <div className="rounded-xl border border-border bg-white p-4">
        <PaymentElement
          options={{
            layout: "tabs",
            paymentMethodOrder: ["pix"],
          }}
        />
      </div>

      {!confirmed && (
        <Button
          onClick={handleConfirm}
          disabled={confirming || !stripe}
          size="lg"
          className="w-full"
        >
          {confirming ? "Processando..." : "Confirmar pagamento Pix"}
        </Button>
      )}

      {/* Countdown */}
      {secondsLeft > 0 && !confirmed && (
        <div className="flex items-center justify-center gap-2 text-sm text-muted-foreground">
          <Clock className="size-4" />
          <span>Expira em {minutes}:{seconds.toString().padStart(2, "0")}</span>
        </div>
      )}

      {secondsLeft === 0 && !confirmed && (
        <p className="text-center text-sm text-error">
          Codigo Pix expirado. Tente novamente.
        </p>
      )}

      {confirmed && (
        <div className="flex items-center justify-center gap-2 text-sm text-primary">
          <CheckCircle className="size-5" />
          <span className="font-semibold">Pagamento confirmado! Redirecionando...</span>
        </div>
      )}

      {error && <p className="text-center text-sm text-error">{error}</p>}
    </div>
  );
}
