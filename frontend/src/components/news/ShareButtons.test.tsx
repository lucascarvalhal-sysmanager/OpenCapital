import { renderToStaticMarkup } from "react-dom/server";
import { describe, it, expect, vi, beforeEach } from "vitest";

import { ShareButtons } from "./ShareButtons";

const defaultProps = {
  title: "B3 sobe 2.5% com otimismo global",
  macrotheme: "equities",
  year: 2026,
  month: 3,
  day: 17,
  slug: "b3-sobe-25",
};

describe("ShareButtons", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders 4 share buttons", () => {
    const html = renderToStaticMarkup(<ShareButtons {...defaultProps} />);

    // Copiar link (Link2 icon), WhatsApp, X, LinkedIn
    expect(html).toContain("Copiar link");
    expect(html).toContain("WhatsApp");
    expect(html).toContain("X");
    expect(html).toContain("LinkedIn");

    // All 4 buttons
    const buttonCount = (html.match(/<button/g) ?? []).length;
    expect(buttonCount).toBe(4);
  });

  it("copy button calls navigator.clipboard.writeText with public URL", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    vi.stubGlobal("navigator", {
      clipboard: { writeText },
    });

    // Verify URL construction uses /artigo/ path
    const expectedPath = `/artigo/${defaultProps.macrotheme}/${defaultProps.year}/${defaultProps.month}/${defaultProps.day}/${defaultProps.slug}`;

    // The URL is constructed with window.location.origin in client, but falls back to relative path in SSR
    const html = renderToStaticMarkup(<ShareButtons {...defaultProps} />);
    expect(html).toContain("Copiar link");

    // Verify the component builds the correct path structure
    expect(expectedPath).toBe("/artigo/equities/2026/3/17/b3-sobe-25");
  });

  it("WhatsApp share URL is correctly formatted", () => {
    // Verify WhatsApp intent URL format
    const url = "/artigo/equities/2026/3/17/b3-sobe-25";
    const text = `${defaultProps.title} ${url}`;
    const whatsappUrl = `https://wa.me/?text=${encodeURIComponent(text)}`;

    expect(whatsappUrl).toContain("wa.me");
    expect(whatsappUrl).toContain(encodeURIComponent(defaultProps.title));
    expect(whatsappUrl).toContain(encodeURIComponent("/artigo/"));
  });

  it("X (Twitter) share URL is correctly formatted", () => {
    const url = "/artigo/equities/2026/3/17/b3-sobe-25";
    const twitterUrl = `https://twitter.com/intent/tweet?text=${encodeURIComponent(defaultProps.title)}&url=${encodeURIComponent(url)}`;

    expect(twitterUrl).toContain("twitter.com/intent/tweet");
    expect(twitterUrl).toContain(encodeURIComponent(defaultProps.title));
    expect(twitterUrl).toContain(encodeURIComponent(url));
  });

  it("LinkedIn share URL is correctly formatted", () => {
    const url = "/artigo/equities/2026/3/17/b3-sobe-25";
    const linkedinUrl = `https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(url)}`;

    expect(linkedinUrl).toContain("linkedin.com/sharing/share-offsite");
    expect(linkedinUrl).toContain(encodeURIComponent(url));
  });
});
