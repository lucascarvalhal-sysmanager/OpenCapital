import Link from "next/link";

export function CheckoutHeader() {
  return (
    <header className="border-b border-border bg-white">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-center px-6">
        <Link href="/" className="text-2xl font-black tracking-tight text-foreground">
          The<span className="text-primary">Open</span>Capital
        </Link>
      </div>
    </header>
  );
}
