# Story 10.2: Frontend — Pluggy Connect Widget e Gestao de Conexoes

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want conectar minhas contas de investimento e gerenciar minhas conexoes,
so that a plataforma tenha acesso aos meus dados reais de investimento.

## Acceptance Criteria

1. Given um trader autenticado, when acessa `/investments/connect` ou secao de conexoes no perfil, then botao "Conectar instituicao" esta disponivel e lista de instituicoes ja conectadas e exibida com: nome, logo, status, data da ultima sincronizacao.
2. Given o trader clica em "Conectar instituicao", when o widget Pluggy Connect e carregado, then frontend solicita Connect Token ao backend (`POST /api/v1/pluggy/connect-token`), widget abre com lista de instituicoes disponiveis, trader seleciona e autentica, callback `onSuccess` recebe o itemId e envia ao backend (`POST /api/v1/pluggy/items`), confirmacao visual e exibida.
3. Given o trader quer conectar mais instituicoes, when clica novamente em "Conectar instituicao", then pode conectar multiplas sem limite.
4. Given o trader quer desconectar uma instituicao, when clica em "Desconectar", then confirmacao e solicitada antes, ao confirmar item e removido via `DELETE /api/v1/pluggy/items/{itemId}` e lista atualiza.
5. Given o Pluggy Connect Widget falha ou e cancelado, when callback `onError` ou `onClose` e disparado, then mensagem amigavel e exibida sem quebrar a pagina.
6. Navegacao: item "Investimentos" adicionado ao menu principal com icone `Wallet` do lucide-react.

## Tasks / Subtasks

- [x] Task 1: Instalar dependencia react-pluggy-connect (AC: 2)
  - [x] `npm install react-pluggy-connect` no workspace frontend
  - [x] Verificar compatibilidade com React 19 e Next.js 16

- [x] Task 2: Criar pagina de gestao de conexoes (AC: 1, 3)
  - [x] Criar `frontend/src/app/(auth)/investments/page.tsx` como client component
  - [x] Implementar estado: loading, lista de items, erro
  - [x] Chamar `GET /api/v1/pluggy/items` via `apiRequest` no mount
  - [x] Exibir lista de instituicoes conectadas com: nome, logo (ou icone fallback), status badge (connected/updating/error), data `lastSyncAt`
  - [x] Estado vazio: CTA "Conecte sua primeira instituicao"
  - [x] Botao "Conectar instituicao" sempre visivel

- [x] Task 3: Integrar Pluggy Connect Widget (AC: 2, 5)
  - [x] Criar componente `frontend/src/components/pluggy/PluggyConnectButton.tsx`
  - [x] Ao clicar no botao, chamar `POST /api/v1/pluggy/connect-token` para obter `accessToken`
  - [x] Renderizar `<PluggyConnect connectToken={token} onSuccess={...} onError={...} onClose={...} />`
  - [x] `onSuccess`: chamar `POST /api/v1/pluggy/items` com `itemId`, recarregar lista de items, exibir toast de sucesso
  - [x] `onError`: exibir toast de erro amigavel
  - [x] `onClose`: fechar widget sem acao (nao exibir erro)
  - [x] Usar `includeSandbox={process.env.NODE_ENV === 'development'}` para testes

- [x] Task 4: Implementar desconexao de instituicao (AC: 4)
  - [x] Adicionar botao "Desconectar" em cada item da lista
  - [x] Dialog de confirmacao antes de desconectar
  - [x] Chamar `DELETE /api/v1/pluggy/items/{itemId}` ao confirmar
  - [x] Recarregar lista apos desconexao
  - [x] Toast de sucesso/erro

- [x] Task 5: Adicionar rota ao menu de navegacao (AC: 6)
  - [x] Adicionar item "Investimentos" ao `DEFAULT_NAV` em `app-header.tsx` com icone `Wallet` do lucide-react
  - [x] Posicionar apos "Agentes" e antes de "Capital School"

## Dev Notes

### Contexto do Desenvolvedor

- Story 10.1 (backend) ja esta implementada — todos os endpoints estao prontos e testados.
- O projeto NAO tem codigo Pluggy no frontend ainda. Esta e a primeira integracao frontend.
- O widget `react-pluggy-connect` e um componente React que abre um modal/overlay para o trader autenticar na instituicao financeira.
- O frontend usa Next.js 16 com App Router, React 19, Tailwind CSS, e lucide-react para icones.
- Estado global via Zustand (auth-store), mas para esta pagina estado local (`useState`) e suficiente.
- Chamadas API via `apiRequest<T>()` de `@/lib/api-client.ts` — ja injeta Bearer token automaticamente.

### Endpoints Backend Disponiveis (Story 10.1)

```
POST /api/v1/pluggy/connect-token
  Auth: Bearer token (trader)
  Body: {} (vazio)
  Response: { data: { accessToken: "eyJ..." } }
  Status: 200

POST /api/v1/pluggy/items
  Auth: Bearer token (trader)
  Body: { itemId: "uuid-do-pluggy" }
  Response: { data: { item: { item_id, institution_name, status, connected_at, ... } } }
  Status: 201

GET /api/v1/pluggy/items
  Auth: Bearer token (trader)
  Response: { data: { items: [{ item_id, institution_name, institution_logo, status, connected_at, last_sync_at, ... }] } }
  Status: 200

DELETE /api/v1/pluggy/items/{item_id}
  Auth: Bearer token (trader)
  Response: { data: { message: "Instituicao desconectada com sucesso." } }
  Status: 200
```

### Modelo de Dados Frontend (types)

```typescript
type PluggyItem = {
  item_id: string;
  institution_name: string;
  institution_logo: string | null;
  connector_id: number;
  status: "connected" | "updating" | "error" | "disconnected";
  pluggy_status: string | null;
  connected_at: string;
  last_sync_at: string | null;
  disconnected_at: string | null;
  error_message: string | null;
};
```

### react-pluggy-connect — Referencia Tecnica

```bash
npm install react-pluggy-connect
```

**Uso basico:**
```tsx
import { PluggyConnect } from 'react-pluggy-connect';

<PluggyConnect
  connectToken="<token-do-backend>"
  includeSandbox={true}  // apenas em dev
  onSuccess={(data) => {
    // data: { item: Item }
    const itemId = data.item.id;
    // POST /api/v1/pluggy/items com { itemId }
  }}
  onError={(error) => {
    // error: { message: string; data?: { item: Item } }
    // Exibir toast de erro
  }}
  onClose={() => {
    // Modal fechado pelo usuario — nao e erro
  }}
/>
```

**Props importantes:**
- `connectToken` (required): token do backend
- `includeSandbox`: mostrar conectores sandbox (dev only)
- `updateItem`: item ID para reconectar um item existente
- `theme`: `'light'` | `'dark'`
- `language`: padrao ja e portugues

### Conformidade Arquitetural

- Pagina em `frontend/src/app/(auth)/investments/page.tsx` — segue pattern de paginas existentes.
- Componente Pluggy em `frontend/src/components/pluggy/PluggyConnectButton.tsx`.
- API calls via `apiRequest` de `@/lib/api-client.ts` — NUNCA fetch direto.
- Icones via `lucide-react` — `Wallet` para investimentos.
- Tailwind CSS para estilizacao — seguir classes existentes do projeto.
- Toast/feedback via pattern existente no projeto (verificar se existe componente toast).
- Responsivo: mobile-first como resto do projeto.

### Requisitos de Bibliotecas e Frameworks

- `react-pluggy-connect` — **NOVA dependencia**, instalar via npm.
- `lucide-react` — ja disponivel, icone `Wallet`.
- Demais deps ja disponíveis: `next`, `react`, `tailwind`, `apiRequest`.

### Requisitos de Estrutura de Arquivos

- **Novos arquivos**:
  - `frontend/src/app/(auth)/investments/page.tsx` — pagina principal
  - `frontend/src/components/pluggy/PluggyConnectButton.tsx` — componente do widget
- **Arquivos a modificar**:
  - `frontend/src/components/app-header.tsx` — adicionar item "Investimentos" ao menu
  - `frontend/package.json` — nova dependencia react-pluggy-connect

### Requisitos de Testes

- Nao ha suite de testes frontend automatizados no projeto — testes manuais.
- Testar manualmente: abrir widget, conectar sandbox, ver lista, desconectar.
- Verificar que widget fecha graciosamente em erro e ao cancelar.
- Verificar responsividade em mobile.

### Previous Story Intelligence

- Story 10.1 (Backend Pluggy): Implementou PluggyService com auth token caching, connect token generation, e item CRUD. 4 endpoints prontos. 19 testes passando. Pattern de response: `{ data: { ... } }` via `success_response()`.
- Aprendizados: API key cache com refresh automatico, disconnect gracefully handles 4xx, audit logging em register e disconnect.
- Arquivos criados: `pluggy_service.py`, `pluggy_router.py`, `pluggy.py` (schemas).

### Git Intelligence Summary

- Commit mais recente: `5956c52 feat(pluggy): add Pluggy API integration for Open Finance item management` — backend completo.
- Menu nav reordenado recentemente em `ff59143`: Dashboard, Klarifeed, Agentes, Capital School.
- Pattern de paginas: `"use client"`, estado local com useState, apiRequest para API calls.
- Pattern de dialog: verificar componentes existentes em `frontend/src/components/ui/`.

### Latest Tech Information

- **react-pluggy-connect v2.10.2**: Componente React oficial, compativel com React 18+. Verificar compatibilidade React 19.
- **PluggyConnect** e um componente que renderiza o modal automaticamente — nao precisa de `<iframe>` manual.
- **Connect Token** expira em 30 minutos — gerar novo a cada vez que o trader abre o widget.
- **Sandbox mode**: `includeSandbox={true}` mostra conectores de teste (util para dev/staging).
- **Idioma**: Widget ja vem em portugues por padrao.
- **Tema**: Suporta `light` e `dark`.

### Project Context Reference

- [Source: _bmad-output/planning-artifacts/epics.md#Epic-10, Story 10.2]
- [Source: _bmad-output/planning-artifacts/prd.md#FR65-FR66]
- [Source: _bmad-output/implementation-artifacts/10-1-backend-integracao-pluggy-api-e-gerenciamento-de-itens.md — story anterior]
- [Source: frontend/src/lib/api-client.ts — apiRequest pattern]
- [Source: frontend/src/components/app-header.tsx — nav menu pattern]
- [Source: frontend/src/app/(auth)/profile/page.tsx — page pattern de referencia]
- [Source: npmjs.com/package/react-pluggy-connect — widget docs]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- All 5 tasks implemented
- react-pluggy-connect installed, works with dynamic import (SSR-safe)
- PluggyConnectButton: fetches connect token, opens widget, handles onSuccess/onError/onClose
- Investments page: list with status badges, skeleton loading, empty state with CTA, disconnect with confirmation dialog
- Navigation: "Investimentos" added after "Agentes" with Wallet icon
- Frontend build succeeds, lint clean (only img warning for external logos — expected)
- Backend 444 tests still pass (zero regression)

### File List

- `frontend/src/app/(auth)/investments/page.tsx` — NEW: investments page with item list and disconnect
- `frontend/src/components/pluggy/PluggyConnectButton.tsx` — NEW: Pluggy Connect widget integration
- `frontend/src/components/app-header.tsx` — added Wallet icon import and "Investimentos" nav item
- `frontend/package.json` — added react-pluggy-connect dependency

## Change Log

- 2026-03-16: Story implemented — all 5 tasks complete, frontend builds clean
