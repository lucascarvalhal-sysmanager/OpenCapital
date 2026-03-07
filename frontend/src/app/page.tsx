import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { OpenCapitalLogo } from "@/components/brand/open-capital-logo"

const colorSwatches = [
  { name: "Capital Black", cls: "bg-capital-black", hex: "#0A0A0A" },
  { name: "Signal Green", cls: "bg-signal-green", hex: "#1C7C54" },
  { name: "Capital White", cls: "bg-capital-white", hex: "#F5F5F0" },
  { name: "Graphite", cls: "bg-graphite", hex: "#1A1A1A" },
  { name: "OC Slate", cls: "bg-oc-slate", hex: "#2A2A2A" },
  { name: "Emerald Deep", cls: "bg-emerald-deep", hex: "#145A3D" },
  { name: "Mint Glow", cls: "bg-mint-glow", hex: "#2A9D6E" },
  { name: "Iron", cls: "bg-iron", hex: "#404040" },
  { name: "Steel", cls: "bg-steel", hex: "#6B7280" },
  { name: "Silver", cls: "bg-silver", hex: "#9CA3AF" },
  { name: "Profit", cls: "bg-profit", hex: "#22C55E" },
  { name: "Loss", cls: "bg-loss", hex: "#EF4444" },
  { name: "Caution", cls: "bg-caution", hex: "#F59E0B" },
  { name: "Info", cls: "bg-info", hex: "#3B82F6" },
]

export default function HomePage() {
  return (
    <main className="min-h-screen p-8 max-w-5xl mx-auto space-y-12">
      {/* Hero */}
      <section className="space-y-4">
        <OpenCapitalLogo
          className="inline-flex items-center gap-3"
          textClassName="text-hero text-capital-black"
          markClassName="size-10 text-capital-black"
        />
        <p className="text-body-lg text-muted-foreground">
          The infrastructure for the new financial intelligence.
        </p>
      </section>

      <Separator />

      {/* Tipografia */}
      <section className="space-y-6">
        <h2 className="text-h2 text-capital-black">Tipografia</h2>
        <div className="space-y-3">
          <p className="text-hero">text-hero — 4rem/1.1 Bold</p>
          <p className="text-display">text-display — 3rem/1.15 Bold</p>
          <p className="text-h1">text-h1 — 2.25rem/1.2 SemiBold</p>
          <p className="text-h2">text-h2 — 1.75rem/1.25 SemiBold</p>
          <p className="text-h3">text-h3 — 1.5rem/1.3 SemiBold</p>
          <p className="text-body-lg">text-body-lg — 1.125rem/1.6</p>
          <p className="text-base">text-base — 1rem/1.5 (default)</p>
          <p className="text-caption">text-caption — 0.75rem/1.4 Medium</p>
          <p className="text-overline uppercase tracking-wider">text-overline — 0.6875rem/1.4 Bold</p>
        </div>

        <h3 className="text-h3 text-capital-black mt-6">Tipografia Financeira (JetBrains Mono)</h3>
        <div className="space-y-3 font-mono">
          <p className="text-price-lg">R$ 1.234.567,89 — text-price-lg</p>
          <p className="text-price">R$ 1.234,56 — text-price</p>
          <p className="text-data">14px data table — text-data</p>
          <p className="text-mono-sm">12px monospace — text-mono-sm</p>
        </div>
      </section>

      <Separator />

      {/* Paleta de Cores */}
      <section className="space-y-6">
        <h2 className="text-h2 text-capital-black">Paleta de Cores</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-7 gap-3">
          {colorSwatches.map((c) => (
            <div key={c.name} className="space-y-1 text-center">
              <div className={`${c.cls} w-full h-12 rounded-lg border border-border-default`} />
              <p className="text-caption text-muted-foreground">{c.name}</p>
              <p className="text-mono-sm font-mono text-muted-foreground">{c.hex}</p>
            </div>
          ))}
        </div>
      </section>

      <Separator />

      {/* Cores Semanticas */}
      <section className="space-y-6">
        <h2 className="text-h2 text-capital-black">Cores Semanticas</h2>
        <div className="flex gap-4 flex-wrap">
          <span className="text-profit font-mono text-price">+12.5%</span>
          <span className="text-loss font-mono text-price">-8.3%</span>
          <span className="text-caution font-mono text-price">~0.2%</span>
          <span className="text-info font-mono text-price">N/A</span>
        </div>
      </section>

      <Separator />

      {/* Botoes */}
      <section className="space-y-6">
        <h2 className="text-h2 text-capital-black">Botoes</h2>
        <div className="flex gap-4 flex-wrap items-center">
          <Button>Primary (Default)</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="destructive">Destructive</Button>
          <Button variant="outline">Outline</Button>
          <Button size="sm">Small</Button>
          <Button size="lg">Large</Button>
        </div>
      </section>

      <Separator />

      {/* Badges */}
      <section className="space-y-6">
        <h2 className="text-h2 text-capital-black">Badges</h2>
        <div className="flex gap-3 flex-wrap">
          <Badge>Default</Badge>
          <Badge variant="secondary">Secondary</Badge>
          <Badge variant="destructive">Destructive</Badge>
          <Badge variant="outline">Outline</Badge>
        </div>
      </section>

      <Separator />

      {/* Cards + Glow */}
      <section className="space-y-6">
        <h2 className="text-h2 text-capital-black">Cards & Glow</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Card>
            <CardHeader>
              <CardTitle>Card Padrao</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground">Card com background Graphite e border padrao.</p>
            </CardContent>
          </Card>

          <Card className="shadow-glow">
            <CardHeader>
              <CardTitle>Card com Glow</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground">shadow-glow: 0 0 20px rgba(28,124,84,0.15)</p>
            </CardContent>
          </Card>

          <Card className="shadow-glow-strong">
            <CardHeader>
              <CardTitle>Card com Glow Strong</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground">shadow-glow-strong: 0 0 40px rgba(28,124,84,0.25)</p>
            </CardContent>
          </Card>
        </div>
      </section>

      <Separator />

      {/* Gradientes */}
      <section className="space-y-6">
        <h2 className="text-h2 text-capital-black">Gradientes</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="h-20 rounded-lg flex items-center justify-center text-capital-black font-medium" style={{ background: 'var(--gradient-capital)' }}>
            gradient-capital
          </div>
          <div className="h-20 rounded-lg flex items-center justify-center text-capital-black font-medium" style={{ background: 'var(--gradient-signal)' }}>
            gradient-signal
          </div>
          <div className="h-20 rounded-lg flex items-center justify-center text-capital-black font-medium border border-border-default" style={{ background: 'var(--gradient-depth)' }}>
            gradient-depth
          </div>
          <div className="h-20 rounded-lg flex items-center justify-center text-capital-black font-medium border border-border-default" style={{ background: 'var(--gradient-surface)' }}>
            gradient-surface
          </div>
        </div>
      </section>

      <Separator />

      {/* Sombras */}
      <section className="space-y-6">
        <h2 className="text-h2 text-capital-black">Sombras</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
          <div className="bg-oc-slate p-4 rounded-lg shadow-sm text-center text-caption">shadow-sm</div>
          <div className="bg-oc-slate p-4 rounded-lg shadow-md text-center text-caption">shadow-md</div>
          <div className="bg-oc-slate p-4 rounded-lg shadow-lg text-center text-caption">shadow-lg</div>
          <div className="bg-oc-slate p-4 rounded-lg shadow-xl text-center text-caption">shadow-xl</div>
        </div>
      </section>

      <Separator />

      {/* Opacity Test */}
      <section className="space-y-6">
        <h2 className="text-h2 text-capital-black">Opacity Modifiers (oklch)</h2>
        <div className="flex gap-4 items-center">
          <div className="bg-primary w-16 h-16 rounded-lg" />
          <div className="bg-primary/75 w-16 h-16 rounded-lg" />
          <div className="bg-primary/50 w-16 h-16 rounded-lg" />
          <div className="bg-primary/25 w-16 h-16 rounded-lg" />
          <span className="text-caption text-muted-foreground">bg-primary → bg-primary/25</span>
        </div>
      </section>
    </main>
  );
}
