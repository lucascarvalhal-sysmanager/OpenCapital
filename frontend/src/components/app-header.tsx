"use client";

import { useState } from "react";
import { signOut } from "firebase/auth";
import {
  Brain,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Menu,
  Newspaper,
  Package,
  ScrollText,
  Shield,
  User,
  Wallet,
  Wrench,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { auth } from "@/lib/firebase";
import { useProfile } from "@/hooks/use-profile";
import { useAuthStore } from "@/stores/auth-store";
import { cn } from "@/lib/utils";

import { OpenCapitalLogo } from "./brand/open-capital-logo";
import { PwaInstallButton } from "./pwa-install-button";
import { ThemeToggle } from "./theme-toggle";

type NavItem = {
  readonly href: string;
  readonly label: string;
  readonly icon: typeof LayoutDashboard;
};

const NAV_BY_ROLE: Record<string, readonly NavItem[]> = {
  admin: [
    { href: "/admin", label: "Painel Admin", icon: Shield },
    { href: "/admin/education", label: "Educacao Admin", icon: GraduationCap },
    { href: "/admin/agents", label: "Agentes Admin", icon: Brain },
    { href: "/admin/audit-logs", label: "Audit Logs", icon: ScrollText },
    { href: "/admin/products", label: "Produtos Admin", icon: Package },
  ],
  operador: [
    { href: "/operator", label: "Painel Operador", icon: Wrench },
  ],
};

const DEFAULT_NAV: readonly NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/news", label: "Klarifeed", icon: Newspaper },
  { href: "/agents", label: "Agentes", icon: Brain },
  { href: "/investments", label: "Investimentos", icon: Wallet },
  { href: "/education/live", label: "Capital School", icon: GraduationCap },
];

export function AppHeader() {
  const pathname = usePathname();
  const router = useRouter();
  const email = useAuthStore((s) => s.email);
  const role = useAuthStore((s) => s.role);
  const [mobileOpen, setMobileOpen] = useState(false);

  const { data: profile } = useProfile();
  const navItems = NAV_BY_ROLE[role ?? ""] ?? DEFAULT_NAV;
  const displayName = profile?.userName ?? email?.split("@")[0] ?? "";

  async function handleLogout() {
    if (auth) {
      await signOut(auth);
    }
    document.cookie = "auth_token=; Path=/; Max-Age=0; SameSite=Lax";
    document.cookie = "user_role=; Path=/; Max-Age=0; SameSite=Lax";
    document.cookie = "must_change_password=; Path=/; Max-Age=0; SameSite=Lax";
    document.cookie = "terms_accepted=; Path=/; Max-Age=0; SameSite=Lax";
    document.cookie = "assessment_completed=; Path=/; Max-Age=0; SameSite=Lax";
    router.replace("/login");
  }

  function isActive(href: string) {
    if (href === "/dashboard") return pathname === href;
    return pathname.startsWith(href);
  }

  return (
    <>
      <header className="sticky top-0 z-[200] border-b border-border/50 bg-card/70 backdrop-blur-xl backdrop-saturate-150">
        {/* Top accent line */}
        <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-primary/25 to-transparent" />

        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4 sm:px-6">
          {/* ─── Left: Logo + Nav ─── */}
          <div className="flex items-center gap-6">
            <Link
              href="/dashboard"
              className="group flex items-center gap-2.5 transition-opacity hover:opacity-90"
            >
              <OpenCapitalLogo
                className="inline-flex items-center gap-2"
                textClassName="text-[15px] font-semibold tracking-tight text-foreground"
                markClassName="size-5 text-signal-green transition-transform group-hover:scale-110"
              />
            </Link>

            {/* Desktop nav */}
            <div className="hidden items-center sm:flex">
              <div className="mr-3 h-5 w-px bg-border/50" />
              <nav className="flex items-center gap-0.5">
                {navItems.map((item) => {
                  const active = isActive(item.href);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      className={cn(
                        "relative inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[13px] font-medium transition-all duration-200",
                        active
                          ? "text-primary"
                          : "text-muted-foreground/70 hover:text-foreground",
                      )}
                    >
                      <item.icon className={cn("size-3.5", active && "text-primary")} />
                      {item.label}
                      {/* Active indicator dot */}
                      {active && (
                        <span className="absolute -bottom-[11px] left-1/2 size-1 -translate-x-1/2 rounded-full bg-primary" />
                      )}
                    </Link>
                  );
                })}
              </nav>
            </div>
          </div>

          {/* ─── Right: User + Actions ─── */}
          <div className="flex items-center gap-2">
            {/* User pill (desktop) — links to profile */}
            {displayName && (
              <Link
                href="/profile"
                className={cn(
                  "hidden items-center gap-2 rounded-full border border-border/40 bg-muted/30 py-1 pl-1 pr-3 transition-colors hover:border-border-hover hover:bg-muted/50 sm:flex",
                  pathname === "/profile" && "border-primary/30 bg-primary/5",
                )}
              >
                <div className="flex size-6 items-center justify-center rounded-full bg-primary/15 text-[10px] font-bold uppercase text-primary">
                  {displayName.charAt(0)}
                </div>
                <span className="text-[12px] font-medium text-muted-foreground">
                  {displayName}
                </span>
              </Link>
            )}

            <PwaInstallButton className="hidden sm:inline-flex" />
            <ThemeToggle />

            {/* Logout (desktop) */}
            <button
              type="button"
              onClick={handleLogout}
              className="hidden items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[12px] font-medium text-muted-foreground/60 transition-colors hover:text-foreground sm:flex"
            >
              <LogOut className="size-3.5" />
              Sair
            </button>

            {/* Mobile hamburger */}
            <button
              type="button"
              onClick={() => setMobileOpen(!mobileOpen)}
              className="flex size-8 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-muted hover:text-foreground sm:hidden"
              aria-label={mobileOpen ? "Fechar menu" : "Abrir menu"}
            >
              {mobileOpen ? <X className="size-4" /> : <Menu className="size-4" />}
            </button>
          </div>
        </div>
      </header>

      {/* ─── Mobile Nav Drawer ─── */}
      {mobileOpen && (
        <div className="fixed inset-0 top-14 z-[199] sm:hidden">
          {/* Backdrop */}
          <div
            className="absolute inset-0 bg-background/80 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />

          {/* Panel */}
          <nav className="relative border-b border-border/40 bg-card p-4 shadow-lg animate-slide-up">
            <div className="space-y-1">
              {navItems.map((item) => {
                const active = isActive(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={cn(
                      "flex items-center gap-3 rounded-xl px-4 py-3 text-data font-medium transition-colors",
                      active
                        ? "bg-primary/10 text-primary"
                        : "text-muted-foreground hover:bg-muted/50 hover:text-foreground",
                    )}
                  >
                    <item.icon className="size-4" />
                    {item.label}
                  </Link>
                );
              })}
            </div>

            {/* Mobile user + profile + logout */}
            <div className="mt-4 border-t border-border/30 pt-4">
              {displayName && (
                <div className="mb-3 flex items-center gap-3 px-4">
                  <div className="flex size-8 items-center justify-center rounded-full bg-primary/15 text-[11px] font-bold uppercase text-primary">
                    {displayName.charAt(0)}
                  </div>
                  <div>
                    <p className="text-data font-medium text-foreground capitalize">{displayName}</p>
                    <p className="text-[11px] text-muted-foreground/60">{email}</p>
                  </div>
                </div>
              )}
              <PwaInstallButton className="mx-4 mb-2 w-fit" />
              <Link
                href="/profile"
                onClick={() => setMobileOpen(false)}
                className={cn(
                  "flex items-center gap-3 rounded-xl px-4 py-3 text-data font-medium transition-colors",
                  pathname === "/profile"
                    ? "bg-primary/10 text-primary"
                    : "text-muted-foreground hover:bg-muted/50 hover:text-foreground",
                )}
              >
                <User className="size-4" />
                Meu Perfil
              </Link>
              <button
                type="button"
                onClick={() => {
                  setMobileOpen(false);
                  void handleLogout();
                }}
                className="flex w-full items-center gap-3 rounded-xl px-4 py-3 text-data font-medium text-loss/80 transition-colors hover:bg-loss/5"
              >
                <LogOut className="size-4" />
                Sair da conta
              </button>
            </div>
          </nav>
        </div>
      )}
    </>
  );
}
