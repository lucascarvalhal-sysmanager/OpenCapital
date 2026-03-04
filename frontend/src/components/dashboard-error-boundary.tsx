"use client";

import React from "react";

export class DashboardErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): { hasError: boolean } {
    return { hasError: true };
  }

  override componentDidCatch(error: Error): void {
    // Mantem erro contido na secao do dashboard.
    console.error("dashboard_section_error", error);
  }

  override render(): React.ReactNode {
    if (this.state.hasError) {
      return (
        <section className="rounded-lg border border-border bg-card p-4" role="article">
          <h2 className="text-lg font-semibold">Performance</h2>
          <p role="alert" className="mt-3 text-sm text-destructive">
            Ocorreu uma falha ao renderizar o dashboard de performance.
          </p>
        </section>
      );
    }
    return this.props.children;
  }
}
