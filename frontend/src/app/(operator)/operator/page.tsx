import { Layers } from "lucide-react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function OperatorPage() {
  return (
    <main className="mx-auto max-w-6xl p-6">
      <div className="animate-capital-reveal">
        <Card className="border border-border">
          <CardHeader className="space-y-2">
            <div className="flex items-center gap-2">
              <div className="flex size-10 items-center justify-center rounded-xl bg-info/10">
                <Layers className="size-5 text-info" />
              </div>
              <div>
                <CardTitle>Painel Operador</CardTitle>
                <CardDescription>Acesso restrito para role operador.</CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-data text-muted-foreground">
              Funcionalidades operacionais serao adicionadas em breve.
            </p>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}
