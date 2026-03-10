import Link from "next/link";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function AdminPage() {
  return (
    <main className="mx-auto max-w-6xl space-y-4 p-6">
      <h1 className="text-h1 tracking-tight">Painel Admin</h1>
      <p className="text-data text-muted-foreground">Gerencie modulos administrativos da plataforma.</p>

      <div className="grid gap-3 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Educacao</CardTitle>
          </CardHeader>
          <CardContent>
            <Link href="/admin/education" className="text-data font-medium text-primary underline-offset-4 hover:underline">
              Ir para Educacao Admin
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Registry de Agentes</CardTitle>
          </CardHeader>
          <CardContent>
            <Link href="/admin/agents" className="text-data font-medium text-primary underline-offset-4 hover:underline">
              Ir para Agentes Admin
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Audit Logs</CardTitle>
          </CardHeader>
          <CardContent>
            <Link href="/admin/audit-logs" className="text-data font-medium text-primary underline-offset-4 hover:underline">
              Ir para Audit Logs
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Gamificacao</CardTitle>
          </CardHeader>
          <CardContent>
            <Link href="/admin/gamification" className="text-data font-medium text-primary underline-offset-4 hover:underline">
              Ir para Gamificacao Admin
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Metricas de Negocio</CardTitle>
          </CardHeader>
          <CardContent>
            <Link href="/admin/metrics" className="text-data font-medium text-primary underline-offset-4 hover:underline">
              Ir para Metricas
            </Link>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}
