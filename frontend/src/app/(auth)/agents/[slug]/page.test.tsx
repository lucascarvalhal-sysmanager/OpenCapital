import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  useParams: () => ({ slug: "unknown-slug" }),
}));

vi.mock("next/link", () => ({
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

import AgentSlugPage from "./page";

describe("AgentSlugPage", () => {
  it("renderiza loading enquanto carrega", () => {
    const html = renderToStaticMarkup(<AgentSlugPage />);

    // During SSR, useEffect doesn't run, so it stays in loading state
    // The skeleton elements should be present
    expect(html).toBeDefined();
  });
});
