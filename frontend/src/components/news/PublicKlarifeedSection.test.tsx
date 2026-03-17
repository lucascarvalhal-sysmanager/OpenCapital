import { renderToStaticMarkup } from "react-dom/server";
import { describe, it, expect, vi, beforeEach } from "vitest";

// Mock next/image
vi.mock("next/image", () => ({
  default: (props: Record<string, unknown>) => {
    const { fill, priority, sizes, ...rest } = props;
    return <img data-testid="mock-image" {...rest} />;
  },
}));

// Mock next/link
vi.mock("next/link", () => ({
  default: ({
    children,
    href,
  }: {
    children: React.ReactNode;
    href: string;
  }) => <a href={href}>{children}</a>,
}));

import { PublicKlarifeedSection } from "./PublicKlarifeedSection";

describe("PublicKlarifeedSection", () => {
  beforeEach(() => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "http://localhost:8080");
  });

  it("renders nothing on initial server render (async load)", () => {
    // On SSR, useState defaults to empty items and loaded=false → returns null
    const html = renderToStaticMarkup(<PublicKlarifeedSection />);
    expect(html).toBe("");
  });

  it("exports the component without errors", () => {
    expect(PublicKlarifeedSection).toBeDefined();
    expect(typeof PublicKlarifeedSection).toBe("function");
  });
});
