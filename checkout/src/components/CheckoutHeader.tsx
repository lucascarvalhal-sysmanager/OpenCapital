import Link from "next/link";

export function CheckoutHeader() {
  return (
    <header className="sticky top-0 z-50 border-b border-border bg-white">
      <div className="mx-auto flex h-14 max-w-5xl items-center justify-center px-6">
        <Link href="/" className="text-lg font-bold tracking-tight text-foreground">
          The<span className="text-primary">Open</span>Capital
        </Link>
      </div>
    </header>
  );
}
