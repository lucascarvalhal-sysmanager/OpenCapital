import { Shield } from "lucide-react";
import Link from "next/link";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function AdminPage() {
  return (
    <main className="mx-auto max-w-6xl p-6">
      <div className="animate-capital-reveal">
        <Card className="border border-border">
          <CardHeader className="space-y-2">
            <div className="flex items-center gap-2">
              <div className="flex size-10 items-center justify-center rounded-xl bg-primary/10">
                <Shield className="size-5 text-primary" />
              </div>
              <div>
                <CardTitle>Painel Admin</CardTitle>
                <CardDescription>Acesso restrito para role admin.</CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Gerencie recursos administrativos da plataforma.
            </p>
            <div className="mt-4">
              <Link
                href="/admin/education"
                className="inline-flex h-8 items-center justify-center rounded-md bg-primary px-3 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
              >
                Abrir Admin de Educacao
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}
