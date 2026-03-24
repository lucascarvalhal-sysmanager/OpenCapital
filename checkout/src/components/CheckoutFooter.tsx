import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";

export function CheckoutFooter() {
  const year = new Date().getFullYear();

  return (
    <footer className="border-t border-[var(--color-border)] bg-white">
      <div className="mx-auto max-w-[1120px] px-6 py-10">
        <div className="flex flex-col gap-8 lg:flex-row lg:items-start lg:justify-between">
          {/* Left — Branding & legal */}
          <div className="space-y-3">
            <OpenCapitalLogo
              className="inline-flex items-center gap-2"
              textClassName="text-[16px] font-semibold tracking-tight text-[var(--color-foreground)]"
              markClassName="size-[18px] text-[var(--color-primary)]"
            />
            <div className="flex flex-wrap items-center gap-1.5 text-[12px] text-[var(--color-muted-foreground)]">
              <span className="cursor-pointer underline-offset-2 hover:underline hover:text-[var(--color-foreground)] transition-colors">Termos de uso</span>
              <span className="text-[var(--color-border)]">·</span>
              <span className="cursor-pointer underline-offset-2 hover:underline hover:text-[var(--color-foreground)] transition-colors">Politica de Privacidade</span>
              <span className="text-[var(--color-border)]">·</span>
              <span className="cursor-pointer underline-offset-2 hover:underline hover:text-[var(--color-foreground)] transition-colors">Central de ajuda</span>
            </div>
            <p className="max-w-[400px] text-[11px] leading-relaxed text-[var(--color-muted-foreground)]/60">
              Av. Brigadeiro Faria Lima, 1234, 10&deg; andar &mdash; Itaim Bibi, Sao Paulo &mdash; SP | (11) 0000-0000
            </p>
            <p className="text-[11px] text-[var(--color-muted-foreground)]/40">
              Copyright &copy; {year} TheOpenCapital. Todos os direitos reservados.
            </p>
          </div>

          {/* Right — Payment info box */}
          <div className="w-full max-w-[340px] rounded-xl border border-[var(--color-border)] bg-[var(--color-muted)] p-5 shadow-[var(--shadow-sm)]">
            <p className="text-[13px] font-medium text-[var(--color-foreground)]">
              Nao encontrou a forma como gostaria de pagar?
            </p>
            <p className="mt-1 text-[12px] text-[var(--color-muted-foreground)]">
              Converse com a gente! Ligue <strong className="text-[var(--color-foreground)]">4003-207</strong> para falarmos sobre as opcoes
            </p>
            <div className="mt-3 space-y-1.5 text-[12px] text-[var(--color-muted-foreground)]">
              <p className="flex items-center gap-2">
                <span className="text-[var(--color-primary)]">✓</span> Aprenda online em qualquer lugar
              </p>
              <p className="flex items-center gap-2">
                <span className="text-[var(--color-primary)]">✓</span> Melhor custo beneficio
              </p>
              <p className="flex items-center gap-2">
                <span className="text-[var(--color-primary)]">✓</span> Teste sem compromisso nos primeiros dias
              </p>
            </div>
          </div>
        </div>

        {/* Bottom powered */}
        <div className="mt-8 flex items-center justify-center gap-1.5 border-t border-[var(--color-border)] pt-5 text-[11px] text-[var(--color-muted-foreground)]/30">
          Powered by <span className="font-medium text-[var(--color-muted-foreground)]/50">TheOpenCapital</span>
        </div>
      </div>
    </footer>
  );
}
