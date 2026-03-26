# Story 9.8: SEO e Indexacao Publica dos Artigos Klarifeed

Status: review

## Story

As a plataforma,
I want que os artigos do Klarifeed sejam indexados por motores de busca,
So that visitantes encontrem nosso conteudo via Google e sejam atraidos para a plataforma.

## Acceptance Criteria

1. **Given** um artigo publicado no Klarifeed **When** um crawler (Googlebot, Bingbot) acessa `/artigo/:macrotheme/:year/:month/:day/:slug` **Then** pagina e renderizada via SSR com HTML completo (nao depende de JS client-side para conteudo) **And** meta tags dinamicas sao geradas por artigo: `<title>` com titulo da noticia, `<meta description>` com primeiro paragrafo (truncado a 160 chars), `og:image` com thumbnail URL, `og:title`, `og:type` article **And** structured data schema.org `NewsArticle` e incluido com: headline, datePublished, author, image, publisher, articleBody (truncado) **And** canonical URL aponta para a URL limpa do artigo

2. **Given** artigos publicados no Klarifeed **When** o sitemap e solicitado via `/sitemap.xml` **Then** sitemap XML dinamico inclui todos os artigos com status "published" **And** cada entry contem: `<loc>` (URL do artigo), `<lastmod>` (published_at), `<changefreq>` daily, `<priority>` 0.7 **And** sitemap inclui tambem paginas estaticas: `/`, `/faq`, `/faq/:slug` (todas as categorias FAQ) **And** sitemap e atualizado automaticamente quando novos artigos sao publicados (dinamico a cada request, com revalidate)

3. **Given** a configuracao de robots.txt **When** um crawler solicita `/robots.txt` **Then** `robots.txt` permite indexacao de `/artigo/*` e `/faq/*` e `/` **And** bloqueia indexacao de rotas autenticadas (`/news/*`, `/dashboard/*`, `/agents/*`, `/profile/*`, `/education/*`, `/investments/*`, `/admin/*`, `/onboarding/*`) **And** aponta para o sitemap: `Sitemap: {baseUrl}/sitemap.xml`

4. **Given** a pagina de artigo publico `/artigo/...` **When** renderizada pelo servidor **Then** canonical URL e incluida nos meta tags **And** `og:url` aponta para a URL canonica **And** `og:site_name` e "OpenCapital" **And** `article:published_time` e incluido nos OpenGraph tags

## Tasks / Subtasks

- [x] Task 1: Adicionar JSON-LD structured data na pagina publica do artigo (AC: #1)
  - [x] 1.1 Em `frontend/src/app/artigo/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx`, adicionar bloco `<script type="application/ld+json">` no JSX retornado
  - [x] 1.2 Structured data segue schema `NewsArticle` do schema.org com: `@type`, `headline`, `datePublished`, `author` (type Organization, name OpenCapital), `image`, `publisher` (type Organization, name OpenCapital, logo), `description`, `mainEntityOfPage`, `articleBody` (texto dos paragrafos concatenado, truncado a 5000 chars)
  - [x] 1.3 Envolver JSON-LD em `dangerouslySetInnerHTML` para garantir rendering SSR correto

- [x] Task 2: Aprimorar generateMetadata da pagina publica do artigo (AC: #1, #4)
  - [x] 2.1 Em `frontend/src/app/artigo/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx`, adicionar `alternates.canonical` com a URL canonica completa
  - [x] 2.2 Adicionar `openGraph.url` com URL canonica
  - [x] 2.3 Adicionar `openGraph.siteName` como "OpenCapital"
  - [x] 2.4 Adicionar `openGraph.publishedTime` com `article.published_at`
  - [x] 2.5 Adicionar `openGraph.locale` como "pt_BR"
  - [x] 2.6 Adicionar `openGraph.authors` como "OpenCapital"

- [x] Task 3: Criar sitemap.xml dinamico (AC: #2)
  - [x] 3.1 Criar `frontend/src/app/sitemap.ts` exportando funcao `sitemap()` conforme Next.js Metadata API
  - [x] 3.2 Buscar artigos publicados via `GET /api/v1/news?limit=50` (iterar com cursor ate esgotar) — endpoint ja aceita acesso sem auth
  - [x] 3.3 Gerar entries para cada artigo: `url` = `/artigo/{macrotheme}/{year}/{month}/{day}/{slug}`, `lastModified` = `published_at`, `changeFrequency` = "daily", `priority` = 0.7
  - [x] 3.4 Adicionar paginas estaticas: `/` (priority 1.0, changeFrequency "daily"), `/faq` (priority 0.5, changeFrequency "monthly"), cada `/faq/{slug}` (priority 0.4, changeFrequency "monthly")
  - [x] 3.5 Obter slugs de FAQ via import direto de `@/lib/faq` (`getAllFaqCategories()`) — funciona em server context

- [x] Task 4: Criar robots.txt (AC: #3)
  - [x] 4.1 Criar `frontend/src/app/robots.ts` exportando funcao `robots()` conforme Next.js Metadata API
  - [x] 4.2 Regras: `User-Agent: *`, `Allow: /`, `Allow: /artigo/`, `Allow: /faq/`, `Disallow: /news/`, `Disallow: /dashboard/`, `Disallow: /agents/`, `Disallow: /profile/`, `Disallow: /education/`, `Disallow: /investments/`, `Disallow: /admin/`, `Disallow: /onboarding/`, `Disallow: /login`, `Disallow: /forgot-password`, `Disallow: /checkout/`
  - [x] 4.3 Incluir `sitemap` apontando para `{baseUrl}/sitemap.xml` — usar `process.env.NEXT_PUBLIC_APP_URL`

- [x] Task 5: Testes (AC: #1, #2, #3)
  - [x] 5.1 Teste unitario para a funcao que gera o JSON-LD: verificar schema correto, campos obrigatorios presentes, truncamento do articleBody
  - [x] 5.2 Teste unitario para a funcao sitemap: mock do fetch, verificar URLs geradas, paginas estaticas incluidas
  - [x] 5.3 Teste unitario para a funcao robots: verificar regras Allow/Disallow, sitemap URL presente

## Dev Notes

### Estado Atual — O que ja existe

A pagina publica do artigo em `frontend/src/app/artigo/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx` **ja implementa**:
- Server Component com SSR completo (nao e client component)
- `generateMetadata()` com `title`, `description`, `openGraph` (title, description, type, images), `twitter` (card, title, images)
- Fetch de dados no servidor via `fetchArticle()` com `next: { revalidate: 300 }`
- HTML semantico com `<article>`, `<header>`, `<h1>`, `<time dateTime>`

O que **falta** adicionar nesta story:
1. JSON-LD structured data (schema.org `NewsArticle`)
2. Canonical URL nos meta tags
3. OpenGraph campos adicionais (`url`, `siteName`, `publishedTime`, `locale`)
4. `sitemap.xml` dinamico
5. `robots.txt`

NAO ha `sitemap.ts` nem `robots.ts` no projeto atualmente.

### Pagina Publica do Artigo — Rota e Estrutura

A rota publica e `/artigo/...` (FORA do grupo `(auth)`), diferente da rota autenticada `/news/...`:

```
frontend/src/app/artigo/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx  ← PUBLICA (SSR)
frontend/src/app/(auth)/news/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx  ← AUTENTICADA
```

A rota publica ja e um Server Component async que faz fetch direto no servidor. Todas as alteracoes de SEO serao feitas APENAS na rota publica (`/artigo/...`).

### JSON-LD Structured Data — Implementacao

Adicionar JSON-LD como bloco `<script>` dentro do JSX retornado pelo componente. NAO usar `generateMetadata` para JSON-LD — Next.js nao tem suporte nativo para isso no metadata object.

```tsx
// Dentro do JSX retornado por PublicArticlePage, no topo do <main>:
const articleBodyText = article.paragraphs.map(p => p.text).join(" ").slice(0, 5000);
const canonicalUrl = `${process.env.NEXT_PUBLIC_APP_URL}/artigo/${macrotheme}/${year}/${month}/${day}/${slug}`;

const jsonLd = {
  "@context": "https://schema.org",
  "@type": "NewsArticle",
  headline: article.title,
  description: article.paragraphs[0]?.text?.slice(0, 160) ?? article.title,
  image: article.thumbnail ?? `${process.env.NEXT_PUBLIC_APP_URL}/open-capital-mark.png`,
  datePublished: article.published_at,
  author: {
    "@type": "Organization",
    name: "OpenCapital",
  },
  publisher: {
    "@type": "Organization",
    name: "OpenCapital",
    logo: {
      "@type": "ImageObject",
      url: `${process.env.NEXT_PUBLIC_APP_URL}/open-capital-mark.png`,
    },
  },
  mainEntityOfPage: {
    "@type": "WebPage",
    "@id": canonicalUrl,
  },
  articleBody: articleBodyText,
};

// No JSX:
<script
  type="application/ld+json"
  dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
/>
```

**IMPORTANTE**: Extrair a construcao do `jsonLd` para uma funcao helper `buildArticleJsonLd(article, canonicalUrl)` em um arquivo separado (ex: `frontend/src/lib/seo.ts`) para facilitar testes unitarios.

### generateMetadata — Campos Adicionais

O `generateMetadata` existente ja retorna `title`, `description`, `openGraph`, `twitter`. Adicionar:

```typescript
export async function generateMetadata({ params }: { params: PageParams }): Promise<Metadata> {
  const { macrotheme, year, month, day, slug } = await params;
  const article = await fetchArticle(macrotheme, year, month, day, slug);
  if (!article) {
    return { title: "Artigo nao encontrado — OpenCapital" };
  }

  const baseUrl = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";
  const canonicalUrl = `${baseUrl}/artigo/${macrotheme}/${year}/${month}/${day}/${slug}`;
  const description = article.paragraphs[0]?.text?.slice(0, 160) ?? article.title;

  return {
    title: `${article.title} — OpenCapital`,
    description,
    alternates: {
      canonical: canonicalUrl,
    },
    openGraph: {
      title: article.title,
      description,
      type: "article",
      url: canonicalUrl,
      siteName: "OpenCapital",
      locale: "pt_BR",
      publishedTime: article.published_at,
      authors: ["OpenCapital"],
      images: article.thumbnail ? [article.thumbnail] : [`${baseUrl}/open-capital-mark.png`],
    },
    twitter: {
      card: "summary_large_image",
      title: article.title,
      description,
      images: article.thumbnail ? [article.thumbnail] : [`${baseUrl}/open-capital-mark.png`],
    },
  };
}
```

### Sitemap — Next.js Metadata API

Next.js suporta `sitemap.ts` no App Router. Criar `frontend/src/app/sitemap.ts`:

```typescript
import type { MetadataRoute } from "next";

import { getAllFaqCategories } from "@/lib/faq";

const BASE_URL = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface NewsItem {
  slug: string;
  macrotheme: string;
  year: number;
  month: number;
  day: number;
  published_at: string;
}

interface NewsResponse {
  data: {
    items: NewsItem[];
    cursor_next: string | null;
  };
}

async function fetchAllPublishedArticles(): Promise<NewsItem[]> {
  const articles: NewsItem[] = [];
  let cursor: string | null = null;

  // Iterar com cursor ate esgotar todos os artigos
  do {
    const params = new URLSearchParams({ limit: "50" });
    if (cursor) params.set("cursor", cursor);

    try {
      const res = await fetch(`${API_URL}/api/v1/news?${params.toString()}`, {
        next: { revalidate: 3600 }, // Revalidate a cada 1h
      });
      if (!res.ok) break;
      const json: NewsResponse = await res.json();
      articles.push(...json.data.items);
      cursor = json.data.cursor_next;
    } catch {
      break;
    }
  } while (cursor);

  return articles;
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const articles = await fetchAllPublishedArticles();

  // Paginas estaticas
  const staticPages: MetadataRoute.Sitemap = [
    {
      url: BASE_URL,
      lastModified: new Date(),
      changeFrequency: "daily",
      priority: 1.0,
    },
    {
      url: `${BASE_URL}/faq`,
      lastModified: new Date(),
      changeFrequency: "monthly",
      priority: 0.5,
    },
  ];

  // FAQ categories
  const faqCategories = getAllFaqCategories();
  const faqPages: MetadataRoute.Sitemap = faqCategories.map((cat) => ({
    url: `${BASE_URL}/faq/${cat.slug}`,
    lastModified: new Date(),
    changeFrequency: "monthly" as const,
    priority: 0.4,
  }));

  // Artigos Klarifeed
  const articlePages: MetadataRoute.Sitemap = articles.map((a) => ({
    url: `${BASE_URL}/artigo/${a.macrotheme}/${a.year}/${a.month}/${a.day}/${a.slug}`,
    lastModified: new Date(a.published_at),
    changeFrequency: "daily" as const,
    priority: 0.7,
  }));

  return [...staticPages, ...faqPages, ...articlePages];
}
```

**IMPORTANTE sobre o endpoint `/api/v1/news`**:
- O endpoint ja aceita chamadas sem autenticacao (usa `OPTIONAL_USER_DEP = Depends(get_optional_user)`)
- O campo `cursor` na response e `cursor_next` (e o `id` do ultimo item, NAO um ISO date como a assinatura sugere)
- O endpoint filtra automaticamente por `status == "published"`
- Campos retornados incluem: `slug`, `macrotheme`, `year`, `month`, `day`, `published_at`

**Sobre `getAllFaqCategories()`**: Esta funcao usa `fs.readFileSync` para ler arquivos Markdown do diretorio `content/faq/`. Funciona no server context do sitemap porque `sitemap.ts` roda no servidor.

### Robots.txt — Next.js Metadata API

Criar `frontend/src/app/robots.ts`:

```typescript
import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  const baseUrl = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";

  return {
    rules: [
      {
        userAgent: "*",
        allow: ["/", "/artigo/", "/faq/"],
        disallow: [
          "/news/",
          "/dashboard/",
          "/agents/",
          "/profile/",
          "/education/",
          "/investments/",
          "/admin/",
          "/onboarding/",
          "/login",
          "/forgot-password",
          "/checkout/",
        ],
      },
    ],
    sitemap: `${baseUrl}/sitemap.xml`,
  };
}
```

### Variavel de Ambiente `NEXT_PUBLIC_APP_URL`

O `layout.tsx` raiz ja usa `process.env.NEXT_PUBLIC_APP_URL` para `metadataBase`:
```typescript
const baseUrl = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";
export const metadata: Metadata = {
  metadataBase: new URL(baseUrl),
  // ...
};
```

Usar a mesma variavel em todos os arquivos de SEO. O valor em producao deve ser `https://app.theopencapital.com.br` (ou o dominio principal do frontend).

### Testes

#### Teste do JSON-LD helper (`frontend/src/lib/seo.test.ts`)

```typescript
import { describe, expect, it } from "vitest";
import { buildArticleJsonLd } from "./seo";

describe("buildArticleJsonLd", () => {
  const article = {
    title: "Titulo do Artigo",
    published_at: "2026-03-15T10:00:00Z",
    thumbnail: "https://example.com/thumb.jpg",
    paragraphs: [
      { text: "Primeiro paragrafo do artigo.", references: [] },
      { text: "Segundo paragrafo.", references: [] },
    ],
  };
  const canonicalUrl = "https://app.theopencapital.com.br/artigo/macro/2026/3/15/slug";

  it("gera schema NewsArticle valido", () => {
    const result = buildArticleJsonLd(article, canonicalUrl);
    expect(result["@context"]).toBe("https://schema.org");
    expect(result["@type"]).toBe("NewsArticle");
    expect(result.headline).toBe("Titulo do Artigo");
    expect(result.datePublished).toBe("2026-03-15T10:00:00Z");
    expect(result.image).toBe("https://example.com/thumb.jpg");
  });

  it("trunca articleBody a 5000 chars", () => {
    const longArticle = {
      ...article,
      paragraphs: [{ text: "x".repeat(6000), references: [] }],
    };
    const result = buildArticleJsonLd(longArticle, canonicalUrl);
    expect(result.articleBody.length).toBeLessThanOrEqual(5000);
  });

  it("usa fallback image quando thumbnail e null", () => {
    const noThumb = { ...article, thumbnail: null };
    const result = buildArticleJsonLd(noThumb, canonicalUrl);
    expect(result.image).toContain("open-capital-mark.png");
  });
});
```

#### Teste do sitemap (`frontend/src/app/sitemap.test.ts`)

Mockar `fetch` global e `@/lib/faq`. Verificar:
- Paginas estaticas `/` e `/faq` presentes
- Artigos mapeados corretamente para URLs `/artigo/...`
- FAQ slugs presentes
- Priority e changeFrequency corretos

#### Teste do robots (`frontend/src/app/robots.test.ts`)

Importar e chamar a funcao `robots()`. Verificar:
- Regra para `*` user agent
- Allow contem `/`, `/artigo/`, `/faq/`
- Disallow contem todas as rotas privadas
- Sitemap URL presente

### Estrutura de Arquivos

```
frontend/src/
  app/
    sitemap.ts                    # NOVO — sitemap XML dinamico
    robots.ts                     # NOVO — robots.txt
    artigo/[macrotheme]/[year]/[month]/[day]/[slug]/
      page.tsx                    # MODIFICADO — adicionar JSON-LD, canonical, OG extras
  lib/
    seo.ts                        # NOVO — helper buildArticleJsonLd()
    seo.test.ts                   # NOVO — testes do helper
```

### Scope — O que NAO implementar nesta story

- **generateStaticParams / SSG**: Nao usar SSG (static generation) para artigos. O volume de artigos e alto e cresce diariamente. SSR com `revalidate: 300` (5 min) ja implementado e suficiente.
- **Sitemap index / sitemap splitting**: So necessario acima de 50.000 URLs. Nao aplicavel no MVP.
- **AMP pages**: Nao previsto.
- **Breadcrumb structured data**: Nice-to-have, nao no escopo desta story.
- **hreflang**: Apenas pt-BR, nao necessario.
- **Backend changes**: Nenhuma alteracao no backend. O endpoint `GET /api/v1/news` ja funciona sem auth e retorna todos os campos necessarios.

### Validacao Manual

Apos implementacao, validar com:
1. **Google Rich Results Test** (https://search.google.com/test/rich-results) — verificar JSON-LD
2. **Facebook Sharing Debugger** (https://developers.facebook.com/tools/debug/) — verificar OG tags
3. **curl** no `/sitemap.xml` — verificar XML valido com URLs de artigos
4. **curl** no `/robots.txt` — verificar regras corretas

### Compatibilidade com metadataBase

O `layout.tsx` raiz define `metadataBase` com `NEXT_PUBLIC_APP_URL`. Isso permite que URLs relativas em `openGraph.images` sejam resolvidas automaticamente pelo Next.js. Porem, para `alternates.canonical` e `openGraph.url`, usar URL absoluta para garantir consistencia.

### Performance e Caching do Sitemap

O `fetch` dentro de `sitemap.ts` usa `next: { revalidate: 3600 }` (1 hora). Isso significa:
- Primeira request gera o sitemap e cacheia por 1h
- Requests subsequentes servem do cache
- Apos 1h, proximo request regenera
- Novos artigos aparecem no sitemap em ate 1h

Isso e aceitavel porque crawlers tipicamente revisitam sitemaps com baixa frequencia (horas/dias).

### References

- [Source: frontend/src/app/artigo/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx — pagina publica existente]
- [Source: frontend/src/app/layout.tsx — metadataBase, NEXT_PUBLIC_APP_URL]
- [Source: frontend/src/app/faq/[slug]/page.tsx — padrao generateMetadata existente]
- [Source: frontend/src/app/page.tsx — metadata estatica da landing page]
- [Source: frontend/src/lib/faq.ts — getAllFaqCategories()]
- [Source: backend/app/api/v1/news_router.py — endpoint list_news com optional auth]
- [Source: backend/app/services/news_service.py — list_news com filtro status=published, cursor pagination]
- [Source: _bmad-output/planning-artifacts/epics.md — Story 9.8 ACs, FR77, FR78]
- [Source: _bmad-output/planning-artifacts/prd.md — SEO requirements para paginas publicas]
- [Source: _bmad-output/implementation-artifacts/9-9-compartilhamento-de-artigos-klarifeed.md — rota publica /artigo/, OG tags]
- [Next.js Metadata API — sitemap: https://nextjs.org/docs/app/api-reference/file-conventions/metadata/sitemap]
- [Next.js Metadata API — robots: https://nextjs.org/docs/app/api-reference/file-conventions/metadata/robots]
- [Schema.org NewsArticle: https://schema.org/NewsArticle]
