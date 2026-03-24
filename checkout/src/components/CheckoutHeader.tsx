import Link from "next/link";

export function CheckoutHeader() {
  return (
    <header className="border-b border-[var(--color-border)] bg-white">
      <div className="mx-auto flex h-[64px] max-w-[1120px] items-center justify-center px-6">
        <Link href="/" className="select-none text-[22px] font-bold tracking-[-0.02em] text-[var(--color-foreground)]">
          <span className="font-light">the</span>open<span className="text-[var(--color-primary)]">capital</span>
        </Link>
      </div>
    </header>
  );
}
