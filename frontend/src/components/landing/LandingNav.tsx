"use client";

import { useState } from "react";
import Link from "next/link";
import { Menu, X } from "lucide-react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";

const NAV_LINKS = [
  { href: "#mercado", label: "Mercado" },
  { href: "#agentes", label: "Agentes" },
  { href: "#noticias", label: "Noticias" },
  { href: "/faq", label: "FAQ", isRoute: true },
];

export function LandingNav() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <nav className="sticky top-0 z-[200] border-b border-border bg-background/80 backdrop-blur-md">
      <div className="mx-auto flex h-12 max-w-7xl items-center justify-between px-4 sm:px-6">
        <OpenCapitalLogo
          className="inline-flex items-center gap-2"
          textClassName="text-[14px] font-semibold tracking-tight text-foreground"
          markClassName="size-4 text-signal-green"
        />

        {/* Desktop nav — right aligned */}
        <div className="hidden items-center gap-5 sm:flex">
          {NAV_LINKS.map((link) =>
            link.isRoute ? (
              <Link
                key={link.href}
                href={link.href}
                className="text-[12px] font-medium text-muted-foreground/60 transition-colors hover:text-foreground"
              >
                {link.label}
              </Link>
            ) : (
              <a
                key={link.href}
                href={link.href}
                className="text-[12px] font-medium text-muted-foreground/60 transition-colors hover:text-foreground"
              >
                {link.label}
              </a>
            ),
          )}
        </div>

        {/* Mobile hamburger */}
        <button
          type="button"
          onClick={() => setMenuOpen(!menuOpen)}
          className="flex size-8 items-center justify-center rounded-md text-muted-foreground/60 transition-colors hover:text-foreground sm:hidden"
          aria-label={menuOpen ? "Fechar menu" : "Abrir menu"}
        >
          {menuOpen ? <X className="size-5" /> : <Menu className="size-5" />}
        </button>
      </div>

      {/* Mobile dropdown */}
      {menuOpen && (
        <div className="border-t border-border/50 bg-background/95 backdrop-blur-md sm:hidden">
          <div className="flex flex-col gap-1 px-4 py-3">
            {NAV_LINKS.map((link) =>
              link.isRoute ? (
                <Link
                  key={link.href}
                  href={link.href}
                  onClick={() => setMenuOpen(false)}
                  className="rounded-lg px-3 py-2 text-[13px] font-medium text-muted-foreground/70 transition-colors hover:bg-card/30 hover:text-foreground"
                >
                  {link.label}
                </Link>
              ) : (
                <a
                  key={link.href}
                  href={link.href}
                  onClick={() => setMenuOpen(false)}
                  className="rounded-lg px-3 py-2 text-[13px] font-medium text-muted-foreground/70 transition-colors hover:bg-card/30 hover:text-foreground"
                >
                  {link.label}
                </a>
              ),
            )}
          </div>
        </div>
      )}
    </nav>
  );
}
