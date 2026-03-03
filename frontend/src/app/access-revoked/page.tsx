export default function AccessRevokedPage() {
  return (
    <main className="mx-auto mt-16 max-w-xl rounded-lg border border-border bg-card p-8 text-center">
      <h1 className="text-2xl font-semibold">Acesso revogado</h1>
      <p className="mt-3 text-sm text-muted-foreground">
        Sua assinatura foi cancelada ou expirada. Renove no Hotmart para recuperar o acesso.
      </p>
      <p className="mt-2 text-sm text-muted-foreground">
        Se voce acredita que isso e um engano, contate o suporte.
      </p>
      <a
        href="/login"
        className="mt-6 inline-block rounded-md border border-border px-4 py-2 text-sm font-medium"
      >
        Ir para login
      </a>
    </main>
  );
}
