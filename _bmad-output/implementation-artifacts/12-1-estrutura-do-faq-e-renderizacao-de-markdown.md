# Story 12.1: Estrutura do FAQ e Renderizacao de Markdown

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a visitante ou usuario,
I want acessar um FAQ organizado por categorias com URLs individuais,
so that eu encontre respostas rapidas e a plataforma possa trackear quais categorias sao mais acessadas.

## Acceptance Criteria

1. **Given** um visitante acessando `/faq`, **When** a pagina carrega, **Then** pagina publica exibe lista de 9 categorias com titulo e descricao breve. **And** cada categoria e um link para `/faq/:slug`. **And** slugs das categorias: `cancelamento-e-reembolso`, `pagamento-e-cobranca`, `meu-plano`, `primeiros-passos`, `programa-de-indicacao`, `quem-somos`, `area-do-assinante`, `dados-e-seguranca`, `privacidade-e-lgpd`.
2. **Given** um visitante acessando `/faq/:slug` (ex: `/faq/cancelamento-e-reembolso`), **When** a pagina carrega, **Then** conteudo da categoria e renderizado a partir de arquivo Markdown localizado no repositorio (ex: `content/faq/cancelamento-e-reembolso.md`). **And** Markdown e convertido para HTML com formatacao adequada (titulos, listas, links, negrito). **And** navegacao lateral ou breadcrumb permite voltar ao indice e navegar entre categorias. **And** meta tags SEO configuradas por categoria (title, description). **And** pagina e SSR/SSG para SEO.
3. **Given** um slug invalido, **When** o visitante acessa `/faq/:slug-inexistente`, **Then** pagina 404 e exibida com link para o indice do FAQ.

## Tasks / Subtasks

- [x] Task 1: Criar estrutura de conteudo Markdown (AC: 2)
  - [x] Criar diretorio `frontend/content/faq/`
  - [x] Criar 9 arquivos `.md` com frontmatter (title, slug, description, order) e conteudo placeholder
  - [x] Frontmatter parseado via leitura manual de YAML header (sem dependencia extra)
  - [x] Arquivos: `cancelamento-e-reembolso.md`, `pagamento-e-cobranca.md`, `meu-plano.md`, `primeiros-passos.md`, `programa-de-indicacao.md`, `quem-somos.md`, `area-do-assinante.md`, `dados-e-seguranca.md`, `privacidade-e-lgpd.md`

- [x] Task 2: Criar utilidade de leitura de FAQ Markdown (AC: 1, 2, 3)
  - [x] Criar `frontend/src/lib/faq.ts` com funcoes:
    - `getAllFaqCategories()`: le todos os `.md` de `content/faq/`, parseia frontmatter, retorna lista ordenada por `order`
    - `getFaqBySlug(slug: string)`: le arquivo especifico, retorna frontmatter + conteudo raw markdown. Retorna `null` se nao encontrado
  - [x] Usar `fs.readFileSync` + `path.join(process.cwd(), 'content/faq/')` — funciona em Server Components (SSR/SSG)
  - [x] Parsear frontmatter manualmente (split por `---`) — sem dependencia extra

- [x] Task 3: Criar pagina indice `/faq` (AC: 1)
  - [x] Criar `frontend/src/app/faq/page.tsx` como Server Component
  - [x] Chamar `getAllFaqCategories()` no server
  - [x] `generateMetadata()` com title "FAQ — OpenCapital" e description SEO
  - [x] Layout: nav bar OpenCapital (mesmo padrao do `/artigo/...`), grid de cards de categorias
  - [x] Cada card: titulo, descricao breve, link para `/faq/${slug}`
  - [x] Footer com link de volta para `/`

- [x] Task 4: Criar pagina de categoria `/faq/[slug]` (AC: 2, 3)
  - [x] Criar `frontend/src/app/faq/[slug]/page.tsx` como Server Component
  - [x] Chamar `getFaqBySlug(slug)` no server. Se `null` → `notFound()`
  - [x] `generateMetadata()` dinamico com title e description do frontmatter
  - [x] Renderizar Markdown com `react-markdown` + `remark-gfm` (JA instalados no projeto)
  - [x] Componentes customizados via `FaqMarkdown.tsx` simplificado (sem logica de chart)
  - [x] Breadcrumb: `FAQ > {Titulo da Categoria}`
  - [x] Sidebar de navegacao entre categorias (lista das 9 categorias com destaque na atual) + mobile fallback

- [x] Task 5: Componente FaqMarkdown (AC: 2)
  - [x] Criar `frontend/src/components/faq/FaqMarkdown.tsx`
  - [x] Reutilizar mapeamento de componentes do `ChatMarkdown.tsx` mas adaptado para pagina (nao chat):
    - `h2` como separador de perguntas (maior, com `mt-10`, border-bottom)
    - `p` com line-height mais generoso (1.8)
    - Sem logica de chart, sem `ChatChart`
    - Links com estilo consistente
  - [x] Importar `react-markdown` e `remark-gfm` (ja no package.json)

- [x] Task 6: Testes (AC: 1, 2, 3)
  - [x] Teste: `getAllFaqCategories()` retorna categorias ordenadas por order
  - [x] Teste: `getFaqBySlug('quem-somos')` retorna conteudo correto
  - [x] Teste: `getFaqBySlug('slug-invalido')` retorna `null`
  - [x] Teste: `FaqMarkdown` renderiza headings, paragrafos, listas, bold e links
  - [x] Testes em `frontend/src/lib/faq.test.ts` e `frontend/src/components/faq/FaqMarkdown.test.tsx`
  - [x] Padrao do projeto: `renderToStaticMarkup` de `react-dom/server` + vitest (sem @testing-library)

## Dev Notes

### Abordagem: Markdown no filesystem, renderizado em Server Components

Os arquivos Markdown ficam em `frontend/content/faq/` e sao lidos pelo Node.js no server (Server Components). Nao ha API backend envolvida — e puro SSR/SSG. O `react-markdown` e `remark-gfm` ja estao instalados no projeto.

### Arquitetura e Restricoes

- **Framework**: Next.js 16.0.10, React 19.2.0
- **CSS**: Tailwind 4.1.12. Design tokens em `globals.css`
- **Markdown**: `react-markdown` v10.1.0 + `remark-gfm` v4.0.1 (JA no package.json)
- **Paginas publicas**: Fora do grupo `(auth)` — rota `/faq` e `/faq/[slug]` sao publicas
- **SEO**: `generateMetadata()` por pagina, Server Components para SSR
- **Frontmatter**: Parsear manualmente (split `---`) ou instalar `gray-matter` se necessario

### Reutilizacao do ChatMarkdown

O componente `ChatMarkdown.tsx` em `src/components/agents/` ja tem mapeamento completo de componentes para `react-markdown`. O `FaqMarkdown` deve reutilizar os mesmos estilos visuais (headings, listas, blockquotes, links, code, tabelas) mas SEM a logica de chart (`ChatChart`, `CHART_LANGUAGES`, `parseChartSpec`) e SEM deteccao de sentimento numerico. Copiar os componentes relevantes e adaptar spacing para contexto de pagina (nao chat).

### Estrutura dos arquivos Markdown

Cada arquivo `.md` em `content/faq/` segue este formato:

```markdown
---
title: "Cancelamento e Reembolso"
slug: "cancelamento-e-reembolso"
description: "Informacoes sobre como cancelar sua assinatura e solicitar reembolso."
order: 1
---

## Como cancelo minha assinatura?

Voce pode cancelar sua assinatura a qualquer momento...

## Qual e a politica de reembolso?

O reembolso segue as regras da Hotmart...
```

### Layout das paginas publicas

Seguir o mesmo padrao visual do `/artigo/[...]/page.tsx`:
- Nav bar com OpenCapital logo + "Entrar" button
- Conteudo centralizado com `max-w-[720px]`
- Back link para pagina anterior
- Footer simples

### Links existentes

O link `/faq` ja existe no nav e no footer da landing page (`page.tsx`). Nao e necessario adicionar novos links.

### Testes no projeto

- Padrao: `renderToStaticMarkup` de `react-dom/server` + vitest
- NAO usar `@testing-library/react` (nao esta no projeto)
- Testes de utilitario (`faq.ts`) podem usar assert direto sem render
- Para `faq.ts`: mockar `fs.readFileSync` com `vi.mock('fs')`

### Project Structure Notes

- `frontend/content/faq/` — NOVO diretorio para arquivos Markdown (9 arquivos)
- `frontend/src/lib/faq.ts` — NOVO utilitario de leitura
- `frontend/src/lib/faq.test.ts` — NOVO teste
- `frontend/src/components/faq/FaqMarkdown.tsx` — NOVO componente de render
- `frontend/src/components/faq/FaqMarkdown.test.tsx` — NOVO teste
- `frontend/src/app/faq/page.tsx` — NOVA pagina indice
- `frontend/src/app/faq/[slug]/page.tsx` — NOVA pagina de categoria

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 12 — Story 12.1 acceptance criteria]
- [Source: frontend/src/components/agents/ChatMarkdown.tsx — mapeamento de componentes react-markdown reutilizavel]
- [Source: frontend/src/app/artigo/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx — padrao de pagina publica com nav/SEO]
- [Source: frontend/package.json — react-markdown v10.1.0, remark-gfm v4.0.1 ja instalados]
- [Source: frontend/src/app/page.tsx — links /faq existentes no nav e footer]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- Task 1: Criados 9 arquivos Markdown em `content/faq/` com frontmatter (title, slug, description, order) e conteudo real cobrindo perguntas frequentes sobre cancelamento, pagamento, planos, primeiros passos, indicacao, quem somos, area do assinante, seguranca e LGPD.
- Task 2: Criado `faq.ts` com `parseFrontmatter()` manual (sem dependencia extra), `getAllFaqCategories()` (leitura + sort por order) e `getFaqBySlug()` (retorna null para slug invalido).
- Task 3: Pagina indice `/faq` como Server Component com generateMetadata SEO, grid de cards de categorias com ChevronRight, nav OpenCapital e footer.
- Task 4: Pagina `/faq/[slug]` como Server Component com generateMetadata dinamico, breadcrumb, sidebar lateral (desktop) com destaque na categoria ativa, navegacao mobile por tags, e notFound() para slug invalido.
- Task 5: Componente `FaqMarkdown` reutilizando estilos do ChatMarkdown sem logica de chart. h2 com border-bottom como separador de perguntas, spacing generoso para leitura.
- Task 6: 6 testes (3 para faq.ts com fs mockado, 3 para FaqMarkdown com renderToStaticMarkup). 112/112 testes passando, 0 lint errors.

### File List

- frontend/content/faq/cancelamento-e-reembolso.md (new)
- frontend/content/faq/pagamento-e-cobranca.md (new)
- frontend/content/faq/meu-plano.md (new)
- frontend/content/faq/primeiros-passos.md (new)
- frontend/content/faq/programa-de-indicacao.md (new)
- frontend/content/faq/quem-somos.md (new)
- frontend/content/faq/area-do-assinante.md (new)
- frontend/content/faq/dados-e-seguranca.md (new)
- frontend/content/faq/privacidade-e-lgpd.md (new)
- frontend/src/lib/faq.ts (new — FAQ utility functions)
- frontend/src/lib/faq.test.ts (new — 3 tests)
- frontend/src/components/faq/FaqMarkdown.tsx (new — markdown renderer)
- frontend/src/components/faq/FaqMarkdown.test.tsx (new — 3 tests)
- frontend/src/app/faq/page.tsx (new — FAQ index page)
- frontend/src/app/faq/[slug]/page.tsx (new — FAQ category page)
