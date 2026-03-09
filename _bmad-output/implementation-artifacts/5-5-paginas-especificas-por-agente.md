# Story 5.5: Paginas Especificas por Agente

Status: ready-for-dev

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want abrir uma pagina propria para cada agente,
so that a interface reflita exatamente o processo daquele agente.

## Acceptance Criteria

1. **Given** um agente suportado pelo produto
   **When** o trader acessa `/agents/{slug}`
   **Then** uma pagina especifica do agente e renderizada
   **And** a tela nao depende de um shell generico de conversa
   **And** os componentes da pagina refletem o caso de uso do agente

2. **Given** agentes com naturezas diferentes
   **When** o trader acessa suas paginas
   **Then** cada pagina pode ter inputs e outputs diferentes
   **And** exemplos suportados incluem upload de imagem, analise de carteira e consolidacao de noticias

3. **Given** um fluxo que exige feedback incremental
   **When** o backend produz atualizacoes em etapas
   **Then** a pagina exibe progresso em tempo real apenas quando necessario (NFR7)

## Tasks / Subtasks

- [ ] Refatorar a navegacao trader para catalogo + paginas dedicadas (AC: 1, 2)
  - [ ] Manter `/agents` como catalogo de modulos suportados
  - [ ] Trocar a dependencia de `/agents/[id]` generico por rotas por `slug`
  - [ ] Garantir 404/estado invalido para `slug` nao suportado

- [ ] Criar paginas iniciais por agente suportado (AC: 1, 2)
  - [ ] `image-analysis`
  - [ ] `portfolio`
  - [ ] `news`
  - [ ] Cada pagina deve ter seu proprio layout, inputs e output panel

- [ ] Remover a centralidade do chat generico (AC: 1, 2)
  - [ ] Revisar `frontend/src/components/agents/AgentPage.tsx`
  - [ ] Revisar `frontend/src/components/agents/AgentChat.tsx`
  - [ ] Revisar `frontend/src/app/(auth)/agents/[id]/page.tsx`
  - [ ] Decidir o que vira componente reaproveitavel e o que deve ser descartado

- [ ] Feedback incremental apenas quando necessario (AC: 3)
  - [ ] Reaproveitar stream/progresso somente em paginas que exigem isso
  - [ ] Evitar carregar conexao persistente em todos os agentes

- [ ] Testes automatizados (AC: 1, 2, 3)
  - [ ] render da pagina por `slug`
  - [ ] estado de agente nao suportado
  - [ ] fluxo de progresso em agente que exige etapas
  - [ ] estados vazios e de indisponibilidade

## Dev Notes

### Story Foundation

- A decisao central desta story: cada agente e uma pagina/produto, nao um chatbot.
- `conversation` deixa de ser taxonomia principal.
- O layout deve ser guiado pelo caso de uso do agente.

### Technical Requirements

- A rota deve ser estavel por `slug`.
- O frontend deve manter um catalogo local dos modulos suportados.
- O shell generico de conversa atual nao deve continuar como base obrigatoria.
- A pagina trader nao deve conhecer URL remota de agente.

### Architecture Compliance

- Reusar o que fizer sentido do dominio atual (`AgentCard`, estados de loading, feedback visual).
- Nao modelar a UX a partir de metadata administrativa ampla.
- Feedback em tempo real e opcional por pagina, nao default global.

### Library / Framework Requirements

- Next.js App Router.
- Reusar shadcn/ui e padroes visuais atuais.
- Code splitting por rota e recomendavel para evitar bundle inutil.

### File Structure Requirements

- Revisar/alterar:
  - `frontend/src/app/(auth)/agents/page.tsx`
  - `frontend/src/app/(auth)/agents/[id]/page.tsx`
  - `frontend/src/components/agents/AgentPage.tsx`
  - `frontend/src/components/agents/AgentChat.tsx`
- Adicionar:
  - `frontend/src/app/(auth)/agents/[slug]/page.tsx` ou estrategia equivalente de roteamento
  - `frontend/src/components/agents/pages/`
  - `frontend/src/lib/agent-catalog.ts`

### Testing Requirements

- Cobrir o catalogo `/agents`
- Cobrir pagina renderizada por `slug`
- Cobrir agente indisponivel
- Cobrir pagina com progresso incremental quando aplicavel

### Previous Story Intelligence

- O codigo atual ja avancou bastante em `workspace + chat + stream`.
- Esta story deve reutilizar apenas o que for util como bloco tecnico, sem manter a premissa errada de UX.
- O risco principal e tentar encaixar paginas especificas dentro do shell de conversa existente.

### Git Intelligence Summary

Commits recentes relevantes:
- `5a28ac5` feat(agents): rewrite agent provider to ADK protocol and add runtime metadata
- `b6b1a18` feat(admin): add runtime metadata fields to agent registry CRUD

Insight acionavel:
- Existe bastante codigo no dominio de agentes; a historia precisa permitir refactor real, nao adaptation por `if/else` em cima do chat.

### Project Context Reference

- Arquivo `project-context.md` nao encontrado no workspace durante esta execucao.
- Contexto derivado de `epics.md`, `ux-design-specification.md`, `architecture.md` e codigo atual de `/agents`.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-5.5-Paginas-Especificas-por-Agente]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#AgentPage]
- [Source: frontend/src/app/(auth)/agents/page.tsx]
- [Source: frontend/src/components/agents/AgentPage.tsx]
- [Source: frontend/src/components/agents/AgentChat.tsx]

## Story Completion Status

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Story rebaselined para pagina dedicada por agente, sem dependencia de chat generico.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Story regenerada apos decisao de produto de tratar cada agente como modulo/processo.

### Completion Notes List

- A tela de agentes deve migrar de `workspace generico` para `paginas especificas por slug`.
- Progresso em tempo real passa a ser capability opcional por pagina.

### File List

- _bmad-output/implementation-artifacts/5-5-paginas-especificas-por-agente.md
