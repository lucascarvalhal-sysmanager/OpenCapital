export function CheckoutFooter() {
  const year = new Date().getFullYear();

  return (
    <footer className="border-t border-border bg-muted/30 py-8">
      <div className="mx-auto max-w-5xl px-6">
        <div className="flex flex-col items-center gap-4 text-center text-xs text-muted-foreground">
          <p className="font-semibold text-foreground">
            The<span className="text-primary">Open</span>Capital
          </p>

          <div className="flex flex-wrap items-center justify-center gap-3">
            <span>Termos de Uso</span>
            <span className="text-border">|</span>
            <span>Politica de Privacidade</span>
            <span className="text-border">|</span>
            <span>Ajuda</span>
          </div>

          <p className="max-w-md leading-relaxed">
            TheOpenCapital Tecnologia LTDA — CNPJ: 00.000.000/0001-00
            <br />
            Rua Exemplo, 123 — Sao Paulo, SP — CEP 01001-000
          </p>

          <p>&copy; {year} TheOpenCapital. Todos os direitos reservados.</p>
        </div>
      </div>
    </footer>
  );
}
