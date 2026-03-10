"use client";

import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

type AdminPageShellProps = {
  overline: string;
  title: string;
  titleAccent?: string;
  subtitle: string;
  icon: ReactNode;
  error?: string | null;
  children: ReactNode;
  className?: string;
};

export function AdminPageShell({
  overline,
  title,
  titleAccent,
  subtitle,
  icon,
  error,
  children,
  className,
}: AdminPageShellProps) {
  return (
    <main className="relative min-h-[calc(100vh-3.5rem)] overflow-hidden">
      {/* Background texture */}
      <div className="pointer-events-none absolute inset-0 texture-dot-grid opacity-40" />
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-primary/[0.03] via-transparent to-transparent" />

      <div className={cn("relative mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8", className)}>
        {/* Back link */}
        <Link
          href="/admin"
          className="group mb-6 inline-flex items-center gap-1.5 text-caption text-muted-foreground/60 transition-colors hover:text-foreground"
        >
          <ArrowLeft className="size-3.5 transition-transform group-hover:-translate-x-0.5" />
          Centro de Controle
        </Link>

        {/* Header */}
        <div className="stagger-children mb-8">
          <div className="flex items-center gap-2">
            <span className="text-primary/60">{icon}</span>
            <p className="text-overline uppercase tracking-[0.2em] text-primary/70">{overline}</p>
          </div>
          <h1 className="mt-2 text-h1 font-bold tracking-tight">
            {title}
            {titleAccent ? (
              <span className="bg-gradient-to-r from-primary to-mint-glow bg-clip-text text-transparent">
                {" "}{titleAccent}
              </span>
            ) : null}
          </h1>
          <p className="mt-1 max-w-lg text-data text-muted-foreground">{subtitle}</p>
        </div>

        {/* Error */}
        {error ? (
          <div className="mb-6 rounded-lg border border-loss/20 bg-loss/5 px-4 py-3 text-data text-loss">
            {error}
          </div>
        ) : null}

        {/* Content */}
        {children}
      </div>
    </main>
  );
}
