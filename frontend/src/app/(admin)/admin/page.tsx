import Link from "next/link";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function AdminPage() {
  return (
    <main className="mx-auto max-w-6xl space-y-4 p-6">
      <h1 className="text-2xl font-bold tracking-tight">Painel Admin</h1>
      <p className="text-sm text-muted-foreground">Gerencie modulos administrativos da plataforma.</p>

      <div className="grid gap-3 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Educacao</CardTitle>
          </CardHeader>
          <CardContent>
            <Link href="/admin/education" className="text-sm font-medium text-primary underline-offset-4 hover:underline">
              Ir para Educacao Admin
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Registry de Agentes</CardTitle>
          </CardHeader>
          <CardContent>
            <Link href="/admin/agents" className="text-sm font-medium text-primary underline-offset-4 hover:underline">
              Ir para Agentes Admin
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Audit Logs</CardTitle>
          </CardHeader>
          <CardContent>
            <Link href="/admin/audit-logs" className="text-sm font-medium text-primary underline-offset-4 hover:underline">
              Ir para Audit Logs
            </Link>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}
