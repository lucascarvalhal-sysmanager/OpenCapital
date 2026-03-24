export function CheckoutFooter() {
  const year = new Date().getFullYear();

  return (
    <footer className="border-t border-border bg-white py-8">
      <div className="mx-auto max-w-6xl px-6">
        {/* Top row: logo + links + contact */}
        <div className="flex flex-col items-start justify-between gap-6 sm:flex-row sm:items-center">
          {/* Logo + links */}
          <div className="flex flex-col gap-2">
            <p className="text-lg font-black text-foreground">
              The<span className="text-primary">Open</span>Capital
            </p>
            <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
              <span className="cursor-pointer underline-offset-2 hover:underline">Termos de uso</span>
              <span>·</span>
              <span className="cursor-pointer underline-offset-2 hover:underline">Politica de Privacidade</span>
              <span>·</span>
              <span className="cursor-pointer underline-offset-2 hover:underline">Central de ajuda</span>
            </div>
            <p className="text-[11px] text-muted-foreground/60">
              Av. Brigadeiro Faria Lima, 1234, 10° andar — Itaim Bibi, Sao Paulo — SP | (11) 0000-0000
            </p>
            <p className="text-[11px] text-muted-foreground/60">
              Copyright &copy; {year} TheOpenCapital. Todos os direitos reservados.
            </p>
          </div>

          {/* Payment info box */}
          <div className="w-full max-w-xs rounded-lg border border-border bg-muted/40 p-4 text-xs text-muted-foreground sm:w-auto">
            <p className="mb-2 text-foreground">
              Nao encontrou a forma como gostaria de pagar? Converse com a gente!
            </p>
            <p className="mb-2">
              Ligue <strong className="text-foreground">4003-207</strong> para falarmos sobre as opcoes
            </p>
            <div className="space-y-1">
              <p className="flex items-center gap-1.5">
                <span className="text-primary">✓</span> Aprenda online em qualquer lugar
              </p>
              <p className="flex items-center gap-1.5">
                <span className="text-primary">✓</span> Melhor custo beneficio
              </p>
              <p className="flex items-center gap-1.5">
                <span className="text-primary">✓</span> Teste sem compromisso nos primeiros dias
              </p>
            </div>
          </div>
        </div>

        {/* Bottom: powered by */}
        <div className="mt-8 flex items-center justify-center gap-1.5 text-[11px] text-muted-foreground/40">
          <span>Powered by</span>
          <span className="font-semibold text-muted-foreground/60">TheOpenCapital</span>
        </div>
      </div>
    </footer>
  );
}
