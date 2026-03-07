import Link from "next/link";

export default function AssessmentOnboardingPage() {
  return (
    <main style={{ maxWidth: 720, margin: "2rem auto", padding: "1rem", lineHeight: 1.5 }}>
      <h1>Assessment de Perfil</h1>
      <p>
        Esta etapa sera implementada na Story 1.6. Por enquanto, voce pode seguir para o dashboard.
      </p>
      <p>
        <Link href="/dashboard">Ir para o dashboard</Link>
      </p>
    </main>
  );
}
