"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle, Clock, Copy } from "lucide-react";

import { apiRequest } from "@/lib/api-client";

type PixPaymentProps = {
  orderId: string;
  productSlug: string;
  pixQrCode?: string;
  pixQrCodeUrl?: string;
};

export function PixPayment({ orderId, productSlug, pixQrCode, pixQrCodeUrl }: PixPaymentProps) {
  const router = useRouter();
  const [copied, setCopied] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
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

  async function handleCopy() {
    if (!pixQrCode) return;
    await navigator.clipboard.writeText(pixQrCode);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  }

  const minutes = Math.floor(secondsLeft / 60);
  const seconds = secondsLeft % 60;

  return (
    <div className="animate-scale-in space-y-6">
      <div className="text-center">
        <p className="text-[14px] font-medium text-[var(--color-foreground)]">
          Escaneie o QR code ou copie o codigo Pix
        </p>
        <p className="mt-0.5 text-[13px] text-[var(--color-muted-foreground)]">
          Abra o app do seu banco para finalizar o pagamento
        </p>
      </div>

      {/* QR Code */}
      {pixQrCodeUrl && (
        <div className="flex justify-center">
          <div className="rounded-2xl border border-[var(--color-border)] bg-white p-5 shadow-[var(--shadow-md)]">
            <img
              src={pixQrCodeUrl}
              alt="QR Code Pix"
              width={200}
              height={200}
              className="mx-auto rounded-lg"
            />
          </div>
        </div>
      )}

      {/* Copyable Pix code */}
      {pixQrCode && (
        <div className="space-y-3">
          <div className="pix-code-box">
            <code>{pixQrCode}</code>
          </div>
          <button
            type="button"
            onClick={handleCopy}
            className={`flex w-full items-center justify-center gap-2 rounded-xl border-[1.5px] px-4 py-3 text-[14px] font-semibold transition-all ${
              copied
                ? "border-[var(--color-primary)] bg-[var(--color-primary-soft)] text-[var(--color-primary)]"
                : "border-[var(--color-border)] bg-white text-[var(--color-foreground)] hover:border-[var(--color-primary)]/40 hover:bg-[var(--color-primary-soft)]/50"
            }`}
          >
            {copied ? <CheckCircle className="size-[18px]" /> : <Copy className="size-[18px]" />}
            {copied ? "Codigo copiado!" : "Copiar codigo Pix"}
          </button>
        </div>
      )}

      {/* Countdown */}
      {secondsLeft > 0 && !confirmed && (
        <div className="flex items-center justify-center gap-2 rounded-xl bg-[var(--color-muted)] px-4 py-2.5 text-[13px] text-[var(--color-muted-foreground)]">
          <Clock className="size-4" />
          <span>Expira em <strong className="tabular-nums font-semibold text-[var(--color-foreground)]">{minutes}:{seconds.toString().padStart(2, "0")}</strong></span>
        </div>
      )}

      {secondsLeft === 0 && !confirmed && (
        <div className="rounded-xl border border-[var(--color-error)]/15 bg-[var(--color-error)]/[0.04] px-4 py-3 text-center text-[13px] text-[var(--color-error)]">
          Codigo Pix expirado. Gere um novo pagamento.
        </div>
      )}

      {confirmed && (
        <div className="flex items-center justify-center gap-2 rounded-xl bg-[var(--color-primary-soft)] px-4 py-3 text-[14px] font-semibold text-[var(--color-primary)]">
          <CheckCircle className="size-5" />
          Pagamento confirmado! Redirecionando...
        </div>
      )}
    </div>
  );
}
