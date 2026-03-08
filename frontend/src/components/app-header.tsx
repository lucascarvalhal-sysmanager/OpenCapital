"use client";

import { signOut } from "firebase/auth";
import { Brain, GraduationCap, LayoutDashboard, LogOut, ScrollText, Shield, Wrench } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { auth } from "@/lib/firebase";
import { useAuthStore } from "@/stores/auth-store";
import { cn } from "@/lib/utils";

import { OpenCapitalLogo } from "./brand/open-capital-logo";
import { ThemeToggle } from "./theme-toggle";
import { Button } from "./ui/button";

export function AppHeader() {
  const pathname = usePathname();
  const router = useRouter();
  const email = useAuthStore((s) => s.email);
  const role = useAuthStore((s) => s.role);

  const navItems =
    role === "admin"
      ? ([
          { href: "/admin", label: "Painel Admin", icon: Shield },
          { href: "/admin/education", label: "Educacao Admin", icon: GraduationCap },
          { href: "/admin/agents", label: "Agentes Admin", icon: Brain },
          { href: "/admin/audit-logs", label: "Audit Logs", icon: ScrollText },
        ] as const)
      : role === "operador"
      ? ([{ href: "/operator", label: "Painel Operador", icon: Wrench }] as const)
      : ([
          { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
          { href: "/agents", label: "Agentes", icon: Brain },
          { href: "/education/live", label: "Capital School", icon: GraduationCap },
        ] as const);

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

  return (
    <header className="sticky top-0 z-[200] border-b border-border bg-card/80 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6">
        <div className="flex items-center gap-8">
          <Link href="/dashboard" className="transition-opacity hover:opacity-80">
            <OpenCapitalLogo
              className="inline-flex items-center gap-2"
              textClassName="text-base font-semibold tracking-tight text-foreground"
              markClassName="size-5 text-signal-green"
            />
          </Link>

          <nav className="hidden items-center gap-1 sm:flex">
            {navItems.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-data font-medium transition-colors",
                    active
                      ? "bg-primary/10 text-primary"
                      : "text-muted-foreground hover:bg-muted hover:text-foreground"
                  )}
                >
                  <item.icon className="size-4" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {email ? (
            <span className="hidden text-data text-muted-foreground sm:block">
              {email}
            </span>
          ) : null}
          <ThemeToggle />
          <Button variant="ghost" size="sm" onClick={handleLogout}>
            <LogOut className="size-4" />
            <span className="hidden sm:inline">Sair</span>
          </Button>
        </div>
      </div>
    </header>
  );
}
