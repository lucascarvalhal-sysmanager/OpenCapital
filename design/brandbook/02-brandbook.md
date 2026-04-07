# OpenCapital — Brandbook v1.0

> Sistema completo de identidade visual.
> Versão 1.0 | Março 2026

---

## 1. Paleta de Cores

### 1.1 Cores Primárias

| Nome | Hex | RGB | Uso | % |
|------|-----|-----|-----|---|
| **Capital Black** | `#0A0A0A` | 10, 10, 10 | Background principal, textos em light mode | 60% |
| **Signal Green** | `#34D399` | 52, 211, 153 | Cor de destaque, CTAs, acentos, sinais positivos | 30% |
| **Capital White** | `#F5F5F0` | 245, 245, 240 | Textos em dark mode, backgrounds claros | 10% |

### 1.2 Cores Secundárias

| Nome | Hex | RGB | Uso |
|------|-----|-----|-----|
| **Graphite** | `#1A1A1A` | 26, 26, 26 | Backgrounds elevados, cards em dark mode |
| **Slate** | `#2A2A2A` | 42, 42, 42 | Bordas sutis, separadores, superfícies |
| **Emerald Deep** | `#059669` | 5, 150, 105 | Variação escura do verde, hover states |
| **Mint Glow** | `#6EE7B7` | 110, 231, 183 | Variação clara do verde, glows, highlights |

### 1.3 Neutros

| Nome | Hex | RGB | Uso |
|------|-----|-----|-----|
| **Iron** | `#404040` | 64, 64, 64 | Texto secundário (dark mode) |
| **Steel** | `#6B7280` | 107, 114, 128 | Texto terciário, placeholders |
| **Silver** | `#9CA3AF` | 156, 163, 175 | Texto desabilitado, labels |
| **Smoke** | `#D1D5DB` | 209, 213, 219 | Bordas em light mode |
| **Cloud** | `#E5E7EB` | 229, 231, 235 | Backgrounds em light mode |
| **Mist** | `#F3F4F6` | 243, 244, 246 | Background base em light mode |

### 1.4 Cores Semânticas

| Nome | Hex | RGB | Uso |
|------|-----|-----|-----|
| **Profit Green** | `#22C55E` | 34, 197, 94 | Lucro, ganho, sucesso |
| **Loss Red** | `#EF4444` | 239, 68, 68 | Perda, erro, alerta crítico |
| **Caution Amber** | `#F59E0B` | 245, 158, 11 | Aviso, atenção, pendente |
| **Info Blue** | `#227BFD` | 34, 123, 253 | Informação, links, dicas |

### 1.5 Gradientes

```css
/* Gradiente Principal — usado em heroes, CTAs premium */
--gradient-capital: linear-gradient(135deg, #059669 0%, #34D399 50%, #6EE7B7 100%);

/* Gradiente de Energia — usado em sinais, pulsos, dados vivos */
--gradient-signal: linear-gradient(135deg, #34D399 0%, #6EE7B7 100%);

/* Gradiente de Profundidade — usado em backgrounds, cards elevados */
--gradient-depth: linear-gradient(180deg, #0A0A0A 0%, #1A1A1A 100%);

/* Gradiente de Texto — usado em headlines de impacto */
--gradient-text: linear-gradient(90deg, #34D399 0%, #6EE7B7 100%);

/* Gradiente de Superfície — overlay sutil em dark mode */
--gradient-surface: linear-gradient(180deg, rgba(52,211,153,0.05) 0%, transparent 100%);
```

### 1.6 Acessibilidade de Contraste

| Combinação | Ratio | WCAG |
|-----------|-------|------|
| Capital White sobre Capital Black | 18.4:1 | AAA |
| Signal Green sobre Capital Black | 9.2:1 | AAA |
| Capital Black sobre Signal Green | 9.2:1 | AAA |
| Iron sobre Capital Black | 3.1:1 | Apenas ícones grandes |
| Steel sobre Capital Black | 4.6:1 | AA |
| Signal Green sobre Graphite | 8.1:1 | AAA |

---

## 2. Tipografia

### 2.1 Sistema Tipográfico em 3 Camadas

#### Display — Inter (Impacto)
Para títulos, headlines, hero sections. Geométrica, limpa, premium.

| Nível | Tamanho | Peso | Line Height | Letter Spacing | Uso |
|-------|---------|------|-------------|----------------|-----|
| Hero | 64px | 700 (Bold) | 1.1 | -0.03em | Hero sections, landing pages |
| Display | 48px | 700 (Bold) | 1.15 | -0.02em | Títulos de seção |
| H1 | 36px | 600 (SemiBold) | 1.2 | -0.02em | Títulos de página |
| H2 | 28px | 600 (SemiBold) | 1.25 | -0.01em | Subtítulos |
| H3 | 24px | 600 (SemiBold) | 1.3 | -0.01em | Títulos de card |
| H4 | 20px | 500 (Medium) | 1.35 | 0 | Títulos menores |

#### Body — Inter (Legibilidade)
Para texto corrido, descrições, UI elements. Mesma família, coesão visual total.

| Nível | Tamanho | Peso | Line Height | Uso |
|-------|---------|------|-------------|-----|
| Body Large | 18px | 400 (Regular) | 1.6 | Parágrafos de destaque |
| Body | 16px | 400 (Regular) | 1.6 | Texto padrão |
| Body Small | 14px | 400 (Regular) | 1.5 | Texto auxiliar, captions |
| Caption | 12px | 500 (Medium) | 1.4 | Labels, timestamps |
| Overline | 11px | 700 (Bold) | 1.3 | Tags, categorias (UPPERCASE) |

#### Mono — JetBrains Mono (Dados e Código)
Para números financeiros, código, dados tabulares, terminais.

| Nível | Tamanho | Peso | Uso |
|-------|---------|------|-----|
| Mono Large | 20px | 500 | Preços, valores grandes |
| Mono | 14px | 400 | Dados tabulares, código |
| Mono Small | 12px | 400 | Timestamps, IDs |

### 2.2 Fontes — Especificação

```css
/* Display + Body */
font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;

/* Monospace — Dados Financeiros */
font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', monospace;
```

**Por que Inter:**
- Otimizada para telas (desenhada especificamente para UI)
- Suporte completo a números tabulares (crítico para dados financeiros)
- Open-source, performance excelente via Google Fonts ou next/font
- Geométrica e limpa — comunica precisão e modernidade
- Amplamente usada em fintech (Stripe, Linear, Vercel)

**Por que JetBrains Mono:**
- Desenhada para legibilidade de código e dados
- Números tabulares perfeitos para tabelas financeiras
- Ligatures opcionais para código
- Open-source, excelente hinting

---

## 3. Logo e Símbolo

### 3.1 Construção

O logo da OpenCapital é composto por:
1. **Wordmark:** "OpenCapital" em tipografia geométrica (Inter Bold ou custom)
2. **Símbolo:** Anel circular formado por pontos discretos — representando dados conectados, ciclo financeiro, ecossistema

### 3.2 Variações Aprovadas

| Variação | Uso | Contexto |
|----------|-----|----------|
| **OpenCapital** + Símbolo | Logo principal | Site, materiais oficiais |
| **theCapital** + Símbolo | Sub-marca Sociedade | Comunidade, eventos |
| Símbolo Standalone (Anel) | Ícone | Favicon, app icon, avatar |
| Símbolo Parcial (Arco "C") | Redução | Espaços mínimos, watermark |
| **theOpenCapital** | Texto only | URLs, menções textuais |
| **OpenCapital . AI** | Sub-produto | APIs, inteligência, produto tech |

### 3.3 Zona de Segurança

Espaço mínimo ao redor do logo: **1x a altura do símbolo** em todas as direções.

### 3.4 Tamanhos Mínimos

| Meio | Tamanho Mínimo |
|------|---------------|
| Digital | 24px de altura do símbolo |
| Impresso | 8mm de altura do símbolo |

### 3.5 Uso sobre Fundos

| Fundo | Versão do Logo |
|-------|---------------|
| Escuro (#0A0A0A a #2A2A2A) | Capital White ou Signal Green |
| Claro (#F5F5F0 a #FFFFFF) | Capital Black |
| Imagem/Foto | Capital White com sombra sutil |
| Signal Green | Capital Black |

### 3.6 Restrições (DON'Ts)

- Não rotacionar o logo
- Não alterar proporções
- Não usar cores não-aprovadas
- Não adicionar sombras, bordas ou efeitos
- Não colocar sobre fundos com baixo contraste
- Não separar wordmark do símbolo fora das variações aprovadas

---

## 4. Design Tokens

### 4.1 Spacing Scale (base 4px)

```css
--space-0: 0;
--space-1: 4px;
--space-2: 8px;
--space-3: 12px;
--space-4: 16px;
--space-5: 20px;
--space-6: 24px;
--space-8: 32px;
--space-10: 40px;
--space-12: 48px;
--space-16: 64px;
--space-20: 80px;
--space-24: 96px;
--space-32: 128px;
```

### 4.2 Border Radius

```css
--radius-none: 0;
--radius-sm: 4px;
--radius-md: 8px;
--radius-lg: 12px;
--radius-xl: 16px;
--radius-2xl: 24px;
--radius-full: 9999px;
```

### 4.3 Shadows & Elevation

```css
/* Sombras — Dark Mode (sombras sutis com verde) */
--shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
--shadow-md: 0 4px 6px rgba(0, 0, 0, 0.4);
--shadow-lg: 0 10px 15px rgba(0, 0, 0, 0.5);
--shadow-xl: 0 20px 25px rgba(0, 0, 0, 0.6);

/* Glow — Efeito de marca */
--glow-green: 0 0 20px rgba(52, 211, 153, 0.15);
--glow-green-strong: 0 0 40px rgba(52, 211, 153, 0.25);
--glow-green-pulse: 0 0 60px rgba(52, 211, 153, 0.1);

/* Sombras — Light Mode */
--shadow-sm-light: 0 1px 2px rgba(0, 0, 0, 0.05);
--shadow-md-light: 0 4px 6px rgba(0, 0, 0, 0.08);
--shadow-lg-light: 0 10px 15px rgba(0, 0, 0, 0.1);
```

### 4.4 Transitions

```css
--transition-fast: 150ms ease;
--transition-base: 250ms ease;
--transition-slow: 400ms ease;
--transition-spring: 500ms cubic-bezier(0.34, 1.56, 0.64, 1);
```

### 4.5 Z-Index Scale

```css
--z-base: 0;
--z-dropdown: 100;
--z-sticky: 200;
--z-overlay: 300;
--z-modal: 400;
--z-toast: 500;
--z-tooltip: 600;
```

---

## 5. Iconografia

### 5.1 Biblioteca

**Lucide React** — ícones lineares, open-source, tree-shakeable.

### 5.2 Especificações

| Propriedade | Valor |
|-------------|-------|
| Tamanho padrão | 24px |
| Stroke width | 1.5px |
| Tamanho pequeno | 16px |
| Tamanho grande | 32px |
| Cor padrão | Herda do texto (currentColor) |
| Cor de destaque | Signal Green (#34D399) |

### 5.3 Ícones Core do Ecossistema

| Conceito | Ícone Lucide | Uso |
|----------|-------------|-----|
| Dados | `BarChart3`, `TrendingUp` | Métricas, gráficos |
| Tempo real | `Activity`, `Zap` | Sinais vivos, processamento |
| Segurança | `Shield`, `Lock` | Segurança, privacidade |
| Inteligência | `Brain`, `Cpu` | IA, processamento |
| Ecossistema | `Network`, `Globe` | Plataforma, conexões |
| Financeiro | `DollarSign`, `Wallet` | Valores, transações |
| Crescimento | `ArrowUpRight`, `Rocket` | Performance, evolução |

---

## 6. Grid e Layout

### 6.1 Sistema de Grid

| Breakpoint | Colunas | Gutter | Margem | Largura Max |
|-----------|---------|--------|--------|-------------|
| Mobile (< 768px) | 4 | 16px | 16px | 100% |
| Tablet (768px - 1024px) | 8 | 24px | 32px | 100% |
| Desktop (1024px - 1440px) | 12 | 24px | 64px | 1280px |
| Wide (> 1440px) | 12 | 32px | auto | 1440px |

### 6.2 Bento Grid

Layout de showcase inspirado no moodboard — cards de tamanhos variados em grid assimétrico.

```css
/* Bento Grid Principal */
.bento-grid {
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  gap: var(--space-4);
}

/* Card sizes */
.bento-card--sm { grid-column: span 3; }  /* 1/4 */
.bento-card--md { grid-column: span 4; }  /* 1/3 */
.bento-card--lg { grid-column: span 6; }  /* 1/2 */
.bento-card--xl { grid-column: span 8; }  /* 2/3 */
.bento-card--full { grid-column: span 12; } /* full */
```

---

## 7. Componentes Visuais

### 7.1 Botões

| Variante | Background | Texto | Borda | Uso |
|----------|-----------|-------|-------|-----|
| **Primary** | Signal Green (#34D399) | Capital Black (#0A0A0A) | none | CTAs principais |
| **Secondary** | transparent | Capital White (#F5F5F0) | 1px Capital White/20% | Ações secundárias |
| **Ghost** | transparent | Steel (#6B7280) | none | Ações terciárias |
| **Danger** | Loss Red (#EF4444) | Capital White | none | Ações destrutivas |

**Estados:**
- Hover: Escurece 10% (primary) ou background sutil (secondary/ghost)
- Active: Escurece 15%
- Disabled: Opacity 50%
- Focus: Ring de 2px Signal Green com offset

**Tamanhos:**
- Small: 32px altura, 12px padding, Body Small
- Medium: 40px altura, 16px padding, Body
- Large: 48px altura, 20px padding, Body Large

**Border Radius:** `--radius-lg` (12px)

### 7.2 Cards

```css
/* Card Base — Dark Mode */
.card {
  background: var(--color-graphite);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: var(--radius-xl);
  padding: var(--space-6);
}

/* Card Elevated — com glow sutil */
.card--elevated {
  background: var(--color-graphite);
  border: 1px solid rgba(52, 211, 153, 0.1);
  box-shadow: var(--glow-green);
}

/* Card Interactive — hover effect */
.card--interactive:hover {
  border-color: rgba(52, 211, 153, 0.2);
  box-shadow: var(--glow-green-strong);
  transform: translateY(-2px);
  transition: var(--transition-base);
}
```

### 7.3 Inputs

```css
/* Input Base */
.input {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: var(--radius-lg);
  padding: var(--space-3) var(--space-4);
  color: var(--color-capital-white);
  font-family: 'Inter', sans-serif;
  font-size: 16px;
}

.input:focus {
  border-color: var(--color-signal-green);
  box-shadow: 0 0 0 3px rgba(52, 211, 153, 0.15);
  outline: none;
}
```

### 7.4 Badges / Tags

| Variante | Background | Texto | Uso |
|----------|-----------|-------|-----|
| Default | White/5% | Silver | Tags genéricas |
| Success | Green/10% | Mint Glow | Positivo, lucro, online |
| Danger | Red/10% | Loss Red | Negativo, perda, erro |
| Warning | Amber/10% | Caution Amber | Atenção, pendente |
| Info | Blue/10% | Info Blue | Informativo, neutro |

---

## 8. Texturas e Efeitos

### 8.1 Noise/Grain

Textura de ruído sutil sobre backgrounds escuros — 2-3% de opacidade. Adiciona profundidade e sofisticação sem comprometer legibilidade.

```css
.texture-grain {
  background-image: url('/textures/grain.png');
  background-size: 200px;
  opacity: 0.03;
  pointer-events: none;
}
```

### 8.2 Dot Grid

Grid de pontos sutis como referência ao símbolo do logo (pontos formando círculo). Usado em backgrounds de seções hero e features.

```css
.texture-dots {
  background-image: radial-gradient(circle, rgba(52,211,153,0.08) 1px, transparent 1px);
  background-size: 24px 24px;
}
```

### 8.3 Glow Effects

Glows verdes sutis para estados hover, cards ativos, sinais em tempo real.

```css
/* Pulse — dados vivos */
@keyframes pulse-green {
  0%, 100% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.2); }
  50% { box-shadow: 0 0 20px 4px rgba(52, 211, 153, 0.1); }
}

/* Scan line — efeito terminal/dados */
@keyframes scan {
  0% { transform: translateY(-100%); }
  100% { transform: translateY(100%); }
}
```

### 8.4 Data Visualization Patterns

Para gráficos e visualizações de dados financeiros:

| Elemento | Cor |
|----------|-----|
| Linha de preço (alta) | Signal Green (#34D399) |
| Linha de preço (queda) | Loss Red (#EF4444) |
| Volume | Steel (#6B7280) com 30% opacidade |
| Grid do gráfico | White com 5% opacidade |
| Cursor/crosshair | Signal Green |
| Área fill (alta) | Signal Green com 10% opacidade |
| Área fill (queda) | Loss Red com 10% opacidade |

---

## 9. Animações e Motion

### 9.1 Princípios de Motion

1. **Purposeful:** Toda animação tem função — guiar, informar, confirmar
2. **Subtle:** Finanças pedem sobriedade. Animações são sutis, nunca exageradas
3. **Fast:** Usuários financeiros valorizam velocidade. Animações são rápidas
4. **Data-driven:** Animações especiais para dados em tempo real (pulso verde, scan lines)

### 9.2 Animações Padrão

| Animação | Duração | Easing | Uso |
|----------|---------|--------|-----|
| Fade In | 250ms | ease-out | Entrada de elementos |
| Slide Up | 300ms | ease-out | Cards, modais |
| Scale In | 200ms | spring | Tooltips, popovers |
| Pulse | 2000ms | ease-in-out | Indicadores ao vivo |
| Number Tick | 150ms | ease | Atualização de preços |

### 9.3 Animações Especiais

```css
/* Capital Reveal — entrada dramática para hero sections */
@keyframes capital-reveal {
  from {
    opacity: 0;
    transform: translateY(20px);
    filter: blur(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
    filter: blur(0);
  }
}

/* Signal Pulse — indicador de dados em tempo real */
@keyframes signal-pulse {
  0% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(1.5); }
  100% { opacity: 0; transform: scale(2); }
}

/* Data Stream — efeito de dados fluindo */
@keyframes data-stream {
  0% { background-position: 0% 0%; }
  100% { background-position: 0% 100%; }
}
```

---

## 10. Dark Mode / Light Mode

### 10.1 Estratégia

**Dark mode é o modo primário** — finanças, dados, terminais. O dark mode é o habitat natural do produto.

Light mode é oferecido como alternativa, mas não é o padrão.

### 10.2 Tokens por Tema

```css
:root, [data-theme="dark"] {
  /* Backgrounds */
  --bg-primary: #0A0A0A;
  --bg-secondary: #1A1A1A;
  --bg-tertiary: #2A2A2A;
  --bg-elevated: #1A1A1A;

  /* Textos */
  --text-primary: #F5F5F0;
  --text-secondary: #9CA3AF;
  --text-tertiary: #6B7280;
  --text-disabled: #404040;

  /* Bordas */
  --border-default: rgba(255, 255, 255, 0.06);
  --border-hover: rgba(255, 255, 255, 0.12);
  --border-active: rgba(52, 211, 153, 0.3);

  /* Accent */
  --accent-primary: #34D399;
  --accent-hover: #059669;
  --accent-glow: rgba(52, 211, 153, 0.15);
}

[data-theme="light"] {
  /* Backgrounds */
  --bg-primary: #FFFFFF;
  --bg-secondary: #F3F4F6;
  --bg-tertiary: #E5E7EB;
  --bg-elevated: #FFFFFF;

  /* Textos */
  --text-primary: #0A0A0A;
  --text-secondary: #6B7280;
  --text-tertiary: #9CA3AF;
  --text-disabled: #D1D5DB;

  /* Bordas */
  --border-default: rgba(0, 0, 0, 0.06);
  --border-hover: rgba(0, 0, 0, 0.12);
  --border-active: rgba(5, 150, 105, 0.3);

  /* Accent */
  --accent-primary: #059669;
  --accent-hover: #047857;
  --accent-glow: rgba(5, 150, 105, 0.1);
}
```

---

## 11. Fotografia e Imagens

### 11.1 Estilo Fotográfico

- **Tom:** Dark, atmosférico, tecnológico
- **Tratamento:** Alto contraste, desaturado com acentos verdes
- **Temas:** Dados, tecnologia, cidades à noite, terminais, gráficos
- **Evitar:** Fotos genéricas de stock, pessoas sorrindo com laptops, moedas/cédulas físicas

### 11.2 Tratamento de Imagem

```css
/* Filtro padrão para fotos */
.image-treatment {
  filter: grayscale(30%) contrast(1.1) brightness(0.9);
}

/* Overlay verde sutil */
.image-overlay {
  background: linear-gradient(
    180deg,
    rgba(10, 10, 10, 0.8) 0%,
    rgba(52, 211, 153, 0.05) 100%
  );
}
```

---

## 12. Aplicações

### 12.1 Website / App

- Dark mode como padrão
- Hero com gradiente de texto verde
- Cards com borda sutil e glow no hover
- Dados financeiros em JetBrains Mono
- Gráficos com Signal Green e Loss Red

### 12.2 Social Media

- Posts com background Capital Black
- Texto em Capital White com destaque em Signal Green
- Logo branco no canto inferior
- Dados/métricas em destaque com Mono font

### 12.3 Apresentações

- Slides escuros (Capital Black)
- Uma cor de destaque (Signal Green)
- Tipografia Inter para títulos, dados em Mono
- Gráficos com paleta do produto

### 12.4 Email / Newsletter

- Header escuro com logo branco
- Body em light mode para legibilidade
- CTAs em Signal Green
- Footer escuro

### 12.5 Papelaria

- Cartão de visita: frente escura com logo verde, verso claro
- Papel timbrado: minimalista, logo no topo, Signal Green como acento
- Envelope: Capital Black com wordmark em Capital White

---

## 13. Do's and Don'ts

### DO's
- Usar Signal Green como acento, não como cor dominante (30% max)
- Manter espaçamento generoso — ar é premium
- Priorizar dark mode em contextos digitais
- Usar JetBrains Mono para todo dado numérico financeiro
- Manter contraste WCAG AA mínimo em todas as combinações
- Usar o gradiente de texto para headlines de impacto

### DON'Ts
- Não usar verde sobre verde (variantes próximas)
- Não exceder 2 pesos tipográficos por composição
- Não usar mais de 3 cores por composição (black + white + green)
- Não aplicar efeitos no logo (sombra, brilho, 3D)
- Não usar fundos coloridos que não sejam da paleta
- Não usar animações longas ou chamativas — sobriedade é lei
- Não misturar fontes fora do sistema (Inter + JetBrains Mono)

---

## 14. Recursos e Downloads

### Fontes
- **Inter:** Google Fonts / next/font (variável)
- **JetBrains Mono:** Google Fonts / JetBrains (variável)

### Ícones
- **Lucide React:** lucide.dev (MIT License)

### Arquivos de Marca
- `logo/opencapital-dark.svg` — logo para fundos escuros
- `logo/opencapital-light.svg` — logo para fundos claros
- `logo/symbol-ring.svg` — símbolo circular standalone
- `logo/symbol-arc.svg` — símbolo parcial (arco C)
- `textures/grain.png` — textura de ruído
- `colors/palette.json` — paleta completa em JSON

---

*OpenCapital Brandbook v1.0*
*Sistema completo de identidade visual*
*Inspirado nos padrões AIOX Squad e Effektra*
