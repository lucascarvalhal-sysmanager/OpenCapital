import { Shield } from "lucide-react";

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
              Funcionalidades administrativas serao adicionadas em breve.
            </p>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}
