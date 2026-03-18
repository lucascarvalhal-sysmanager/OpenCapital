import { describe, it, expect } from "vitest";
import fs from "fs";
import path from "path";

const PUBLIC_DIR = path.join(process.cwd(), "public");
const manifest = JSON.parse(
  fs.readFileSync(path.join(PUBLIC_DIR, "manifest.json"), "utf-8"),
);

describe("PWA manifest integrity", () => {
  it("has required fields", () => {
    expect(manifest.name).toBe("OpenCapital");
    expect(manifest.short_name).toBeTruthy();
    expect(manifest.start_url).toBe("/dashboard");
    expect(manifest.display).toBe("standalone");
    expect(manifest.theme_color).toBeTruthy();
    expect(manifest.background_color).toBeTruthy();
    expect(manifest.orientation).toBe("portrait");
  });

  it("has icons in all required sizes", () => {
    const requiredSizes = [
      "72x72",
      "96x96",
      "128x128",
      "144x144",
      "152x152",
      "192x192",
      "384x384",
      "512x512",
    ];

    const iconSizes = manifest.icons
      .filter(
        (i: { purpose?: string }) => !i.purpose || i.purpose !== "maskable",
      )
      .map((i: { sizes: string }) => i.sizes);

    for (const size of requiredSizes) {
      expect(iconSizes, `missing icon size ${size}`).toContain(size);
    }
  });

  it("has a maskable icon", () => {
    const maskable = manifest.icons.find(
      (i: { purpose?: string }) => i.purpose === "maskable",
    );
    expect(maskable, "maskable icon missing").toBeTruthy();
    expect(maskable.sizes).toBe("512x512");
  });

  it("all icon files exist on disk", () => {
    for (const icon of manifest.icons) {
      const filePath = path.join(PUBLIC_DIR, icon.src);
      expect(fs.existsSync(filePath), `${icon.src} missing`).toBe(true);
    }
  });

  it("apple-touch-icon exists", () => {
    const applePath = path.join(PUBLIC_DIR, "icons", "apple-touch-icon.png");
    expect(fs.existsSync(applePath)).toBe(true);
  });
});
