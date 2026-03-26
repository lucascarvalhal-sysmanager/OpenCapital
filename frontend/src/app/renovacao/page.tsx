"use client";

import { signOut } from "firebase/auth";
import { CalendarX2, ExternalLink, Loader2, LogOut } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { auth } from "@/lib/firebase";

type Product = {
  id: string;
  name: string;
  slug: string;
  description: string;
  image_url: string;
  price_cash_cents: number;
  price_installment_total_cents: number;
  installments: number;
  payment_methods: string[];
};

function formatBRL(cents: number): string {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
  }).format(cents / 100);
}

export default function RenovacaoPage() {
  const router = useRouter();
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchProducts() {
      try {
        const baseUrl = process.env.NEXT_PUBLIC_API_URL;
        if (!baseUrl) return;
        const res = await fetch(`${baseUrl}/api/v1/checkout/products`);
        const json = await res.json();
        if (res.ok) {
          const data = json?.data;
          const items = data?.products ?? data?.items ?? (Array.isArray(data) ? data : []);
          setProducts(items);
        }
      } catch {
        // silent
      } finally {
        setLoading(false);
      }
    }
    fetchProducts();
  }, []);

  async function handleLogout() {
    if (auth) {
      try { await signOut(auth); } catch { /* ignore */ }
    }
    router.replace("/login");
  }

  const checkoutUrl = process.env.NEXT_PUBLIC_CHECKOUT_URL ?? "https://checkout.theopencapital.com.br";

  return (
    <div className="w-full max-w-md px-6">
      <div className="flex flex-col items-center text-center">
        <div className="mb-6 flex size-16 items-center justify-center rounded-2xl border border-white/[0.06] bg-white/[0.03]">
          <CalendarX2 className="size-8 text-amber-400/80" />
        </div>

        <h1 className="text-[22px] font-semibold text-white">
          Sua assinatura expirou
        </h1>
        <p className="mt-2 text-[14px] leading-relaxed text-white/40">
          Renove para continuar acessando a plataforma com todos os recursos.
        </p>
      </div>

      <div className="mt-8 space-y-4">
        {loading && (
          <div className="flex justify-center py-8">
            <Loader2 className="size-6 animate-spin text-white/30" />
          </div>
        )}

        {!loading && products.length === 0 && (
          <p className="py-4 text-center text-[13px] text-white/30">
            Nenhum produto disponivel no momento.
          </p>
        )}

        {products.map((product) => (
          <div
            key={product.id}
            className="rounded-xl border border-white/[0.06] bg-white/[0.03] p-5"
          >
            <h2 className="text-[16px] font-medium text-white">{product.name}</h2>
            {product.description && (
              <p className="mt-1 text-[13px] text-white/40">{product.description}</p>
            )}
            <div className="mt-3 text-[20px] font-semibold text-signal-green">
              {formatBRL(product.price_cash_cents)}
              {product.price_installment_total_cents > 0 && product.installments > 1 && (
                <span className="ml-2 text-[13px] font-normal text-white/30">
                  ou {product.installments}x de {formatBRL(Math.round(product.price_installment_total_cents / product.installments))}
                </span>
              )}
            </div>
            <a
              href={`${checkoutUrl}/${product.slug}`}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-4 flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-signal-green text-[14px] font-semibold text-white transition-colors hover:bg-mint-glow"
            >
              Renovar Assinatura
              <ExternalLink className="size-4" />
            </a>
          </div>
        ))}
      </div>

      <button
        onClick={handleLogout}
        className="mt-8 flex w-full items-center justify-center gap-2 py-3 text-[13px] text-white/30 transition-colors hover:text-white/50"
      >
        <LogOut className="size-4" />
        Sair da conta
      </button>
    </div>
  );
}
