import { useState } from "react";

import { Button } from "@/components/ui/button";

type AgentDeleteDialogProps = {
  agentName: string;
  disabled?: boolean;
  onConfirm: () => Promise<void> | void;
};

export function AgentDeleteDialog({ agentName, disabled, onConfirm }: AgentDeleteDialogProps) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <Button type="button" variant="destructive" size="sm" disabled={disabled} onClick={() => setIsOpen(true)}>
        Remover
      </Button>
      {isOpen ? (
        <div className="fixed inset-0 z-50 grid place-items-center bg-black/30 p-4">
          <div className="w-full max-w-md rounded-lg border border-border bg-card p-4 shadow-sm">
            <h3 className="text-base font-semibold">Confirmar remocao</h3>
            <p className="mt-2 text-data text-muted-foreground">
              Deseja remover o agente <strong>{agentName}</strong>? Esta acao nao pode ser desfeita.
            </p>
            <div className="mt-4 flex justify-end gap-2">
              <Button type="button" variant="outline" onClick={() => setIsOpen(false)}>
                Cancelar
              </Button>
              <Button
                type="button"
                variant="destructive"
                onClick={async () => {
                  await onConfirm();
                  setIsOpen(false);
                }}
              >
                Confirmar exclusao
              </Button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
