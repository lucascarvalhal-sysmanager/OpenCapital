import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { WeeklySchedule } from "./WeeklySchedule";

describe("WeeklySchedule", () => {
  it("renderiza estado vazio com mensagem literal", () => {
    const html = renderToStaticMarkup(
      <WeeklySchedule classes={[]} isLoading={false} error={null} onRetry={() => undefined} />
    );

    expect(html).toContain("Nenhuma aula programada para esta semana");
  });

  it("renderiza timeline com cards quando ha aulas", () => {
    const html = renderToStaticMarkup(
      <WeeklySchedule
        classes={[
          {
            id: "class-1",
            title: "Aula de Abertura",
            professor: "Ana",
            category: "bases",
            sessionType: "ao-vivo",
            scheduledAt: "2026-03-10T12:00:00+00:00",
            durationMinutes: 60,
          }
        ]}
        isLoading={false}
        error={null}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("Aula de Abertura");
    expect(html).toContain("ao-vivo");
  });
});
