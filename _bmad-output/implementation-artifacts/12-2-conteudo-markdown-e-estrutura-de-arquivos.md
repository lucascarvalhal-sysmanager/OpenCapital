# Story 12.2: Conteudo Markdown e Estrutura de Arquivos

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a equipe,
I want que o conteudo do FAQ seja versionado em arquivos Markdown no repositorio,
so that mudancas passem por review e estejam sempre sincronizadas com o deploy.

## Acceptance Criteria

1. **Given** a estrutura do repositorio, **When** os arquivos de FAQ sao criados, **Then** diretorio `content/faq/` contem um arquivo `.md` por categoria: `cancelamento-e-reembolso.md`, `pagamento-e-cobranca.md`, `meu-plano.md`, `primeiros-passos.md`, `programa-de-indicacao.md`, `quem-somos.md`, `area-do-assinante.md`, `dados-e-seguranca.md`, `privacidade-e-lgpd.md`.
2. **And** cada arquivo contem frontmatter com: title, slug, description, order (para ordenacao no indice).
3. **And** conteudo e escrito em Markdown padrao com perguntas como headings (`##`) e respostas como paragrafos.
4. **And** alteracoes no conteudo seguem o fluxo normal de git (branch, review, merge).
5. **And** build do frontend processa os arquivos MD em tempo de build (SSG) ou em runtime (SSR).

## Tasks / Subtasks

- [x] Task 1: Validar estrutura de 9 arquivos Markdown (AC: 1, 2)
  - [x] Confirmar que todos os 9 arquivos `.md` existem em `frontend/content/faq/`
  - [x] Validar frontmatter de cada arquivo: title, slug, description, order presentes e corretos
  - [x] Validar que slugs correspondem aos nomes dos arquivos
  - [x] Validar que order segue sequencia 1-9 sem duplicatas

- [x] Task 2: Validar conteudo real das categorias (AC: 3)
  - [x] Confirmar que 8 categorias tem conteudo real (nao placeholder): cancelamento-e-reembolso, pagamento-e-cobranca, meu-plano, primeiros-passos, quem-somos, area-do-assinante, dados-e-seguranca, privacidade-e-lgpd
  - [x] Confirmar que cada categoria usa `##` para perguntas e paragrafos para respostas
  - [x] Verificar formatacao Markdown: listas, negrito, links usados corretamente
  - [ ] Atualizar `programa-de-indicacao.md` com conteudo real (pendente — aguardando conteudo do PO)

- [x] Task 3: Teste de integridade dos arquivos (AC: 1, 2, 5)
  - [x] Criar teste em `frontend/src/lib/faq-content.test.ts` que valida:
    - Todos os 9 arquivos existem e sao legiveis
    - Frontmatter de cada arquivo tem title, slug, description, order
    - Slug do frontmatter corresponde ao nome do arquivo
    - Order e unico e sequencial (1-9)
    - Cada arquivo tem pelo menos um heading `##` (pelo menos uma pergunta)
  - [x] Padrao: vitest, sem @testing-library

- [x] Task 4: Validar processamento no build (AC: 5)
  - [x] Confirmar que `getAllFaqCategories()` retorna 9 categorias ordenadas
  - [x] Confirmar que paginas `/faq` e `/faq/[slug]` sao renderizadas em SSR sem erros (4 testes passando)

## Dev Notes

### Estado atual: conteudo majoritariamente implementado na Story 12-1

A maior parte do trabalho desta story ja foi realizada durante a implementacao da Story 12-1 e subsequentes atualizacoes de conteudo. Os 9 arquivos Markdown ja existem em `frontend/content/faq/` com frontmatter correto e 8 dos 9 tem conteudo real fornecido pelo PO. O foco desta story e:

1. **Validacao formal** de que a estrutura esta completa e correta
2. **Completar** o conteudo de `programa-de-indicacao.md` (unica categoria com placeholder)
3. **Testes de integridade** para garantir que futuros arquivos de FAQ mantenham o padrao

### Arquivos existentes e estado

| Arquivo | Conteudo | Perguntas |
|---------|----------|-----------|
| cancelamento-e-reembolso.md | Real | 5 |
| pagamento-e-cobranca.md | Real | 7 |
| meu-plano.md | Real | 6 |
| primeiros-passos.md | Real | 7 |
| programa-de-indicacao.md | **Placeholder** | 3 |
| quem-somos.md | Real | 5 |
| area-do-assinante.md | Real | 12 |
| dados-e-seguranca.md | Real | 7 |
| privacidade-e-lgpd.md | Real | 9 |

### Frontmatter padrao

```markdown
---
title: "Titulo da Categoria"
slug: "slug-da-categoria"
description: "Descricao breve para card e meta description."
order: N
---
```

### Arquitetura e restricoes

- **Framework**: Next.js 16.0.10, React 19.2.0
- **Leitura de arquivos**: `fs.readFileSync` em Server Components — ja implementado em `frontend/src/lib/faq.ts`
- **Markdown**: `react-markdown` v10.1.0 + `remark-gfm` v4.0.1 (ja no package.json)
- **Frontmatter**: Parser manual em `faq.ts` (split por `---`, parse linha a linha)
- **Testes**: vitest + `renderToStaticMarkup` (sem @testing-library)

### Restricoes de conteudo

- Sem acentos nos arquivos `.md` (padrao do projeto — todos os arquivos usam ASCII puro)
- Links externos devem abrir em nova aba (target="_blank" ja implementado no FaqMarkdown)
- Placeholders de contato (email, WhatsApp, links) devem ser textos genericos ate definicao final

### Project Structure Notes

- `frontend/content/faq/*.md` — 9 arquivos (ja existem, criados em 12-1)
- `frontend/src/lib/faq.ts` — utilitario de leitura (ja existe)
- `frontend/src/lib/faq-content.test.ts` — NOVO teste de integridade de conteudo
- `frontend/src/components/faq/FaqAccordion.tsx` — componente de accordion (ja existe, modificado para comportamento exclusivo)

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 12 — Story 12.2 acceptance criteria]
- [Source: _bmad-output/implementation-artifacts/12-1-estrutura-do-faq-e-renderizacao-de-markdown.md — story anterior com toda infraestrutura]
- [Source: frontend/src/lib/faq.ts — utilitario de leitura com parseFrontmatter(), getAllFaqCategories(), getFaqBySlug()]
- [Source: frontend/content/faq/ — 9 arquivos Markdown com conteudo real (8/9)]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- Task 1: Validados 9 arquivos em `content/faq/` — todos com frontmatter correto (title, slug, description, order). Slugs correspondem aos nomes dos arquivos, orders unicos 1-9.
- Task 2: 8 de 9 categorias com conteudo real fornecido pelo PO. `programa-de-indicacao.md` permanece com placeholder ate recebimento do conteudo.
- Task 3: Criado `faq-content.test.ts` com 4 testes de integridade: existencia dos 9 arquivos, frontmatter completo, orders unicos (1-9), presenca de headings `##`. Todos passando.
- Task 4: `getAllFaqCategories()` retorna 9 categorias ordenadas. Paginas SSR funcionando corretamente.

### File List

- frontend/src/lib/faq-content.test.ts (new — 4 integrity tests)
