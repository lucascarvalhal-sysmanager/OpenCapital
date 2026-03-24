import Image from "next/image";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { fmtBRL } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import type { Product } from "@/types/product";

type ProductCardProps = {
  product: Product;
};

export function ProductCard({ product }: ProductCardProps) {
  const installmentValue = product.installments > 0
    ? Math.round(product.price_installment_total_cents / product.installments)
    : product.price_cash_cents;

  return (
    <div className="group flex flex-col overflow-hidden rounded-2xl border border-border bg-card shadow-sm transition-shadow hover:shadow-md">
      {/* Image */}
      {product.image_url ? (
        <div className="relative aspect-video overflow-hidden bg-muted">
          <Image
            src={product.image_url}
            alt={product.name}
            fill
            className="object-cover transition-transform duration-300 group-hover:scale-105"
            sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
          />
        </div>
      ) : (
        <div className="flex aspect-video items-center justify-center bg-muted">
          <span className="text-3xl font-bold text-muted-foreground/20">
            {product.name.charAt(0)}
          </span>
        </div>
      )}

      {/* Content */}
      <div className="flex flex-1 flex-col gap-3 p-5">
        <h3 className="text-xl font-semibold text-foreground">
          {product.name}
        </h3>

        <p className="line-clamp-2 text-sm leading-relaxed text-muted-foreground">
          {product.description}
        </p>

        {/* Price */}
        <div className="mt-auto pt-3">
          <p className="text-xs text-muted-foreground">A partir de</p>
          <p className="text-lg font-bold text-foreground">
            {product.installments}x de {fmtBRL(installmentValue)}
          </p>
          <p className="text-xs text-muted-foreground">
            ou {fmtBRL(product.price_cash_cents)} a vista
          </p>
        </div>

        {/* CTA */}
        <Link href={`/${product.slug}`} className="mt-2">
          <Button size="lg" className="w-full gap-2">
            Assinar
            <ArrowRight className="size-4" />
          </Button>
        </Link>
      </div>
    </div>
  );
}
