import Link from "next/link";

import { Button } from "@/components/ui/button";

export default function SettingsPage() {
  return (
    <main className="mx-auto mt-10 max-w-2xl rounded-lg border border-border bg-card p-6">
      <h1 className="text-2xl font-semibold">Configuracoes</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        Revise preferencias da conta e refaca seu assessment quando desejar.
      </p>
      <div className="mt-6">
        <Button asChild>
          <Link href="/assessment">Refazer assessment</Link>
        </Button>
      </div>
    </main>
  );
}
