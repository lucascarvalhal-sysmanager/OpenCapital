import Link from "next/link";
import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";

export function CheckoutHeader() {
  return (
    <header className="border-b border-[var(--color-border)] bg-white">
      <div className="mx-auto flex h-[64px] max-w-[1120px] items-center justify-center px-6">
        <Link href="/" className="transition-opacity hover:opacity-80">
          <OpenCapitalLogo
            className="inline-flex items-center gap-2.5"
            textClassName="text-[20px] font-semibold tracking-tight text-[var(--color-foreground)]"
            markClassName="size-[22px] text-[var(--color-primary)]"
          />
        </Link>
      </div>
    </header>
  );
}
