# Story 1.7: Pagina de Perfil e Visualizacao de Assessment

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader autenticado,
I want visualizar meu perfil com os dados do assessment e nivel de classificacao,
so that eu possa revisar minhas informacoes, entender como meu nivel foi classificado e ter uma visao consolidada do meu perfil na plataforma.

## Acceptance Criteria

1. Dado um trader autenticado, quando acessa `/profile`, entao visualiza seus dados de perfil incluindo nome, nivel e informacoes do assessment.
2. O nivel do trader (`iniciante`, `intermediario`, `avancado`) e exibido com destaque visual (badge com cor distinta por nivel).
3. As respostas do assessment sao exibidas de forma legivel (labels descritivos, nao valores brutos como `0_1` ou `curto_prazo`).
4. A data de conclusao do assessment e exibida formatada em pt-BR.
5. O perfil exibe informacoes de assinatura e status da conta (role, email, plano).
6. A navegacao principal (header) inclui link para a pagina de perfil.
7. Dado um trader que ainda nao completou o assessment, quando acessa `/profile`, entao visualiza mensagem indicando que o assessment nao foi completado (sem quebrar a pagina).
8. A pagina de perfil segue o design system OpenCapital existente e eh responsiva (desktop e mobile).

## Tasks / Subtasks

- [x] Criar tipos TypeScript para resposta do perfil (AC: 1, 3)
  - [x] Criar `frontend/src/lib/profile.ts` com type `UserProfile` mapeando os campos do `GET /api/v1/users/me/profile`
  - [x] Criar helpers de formatacao: labels descritivos para enums do assessment (`investmentProfile`, `investmentMode`, `experienceYears`, `riskToleranceLevel`, `marketKnowledge`)
  - [x] Criar helper de formatacao de `traderLevel` para label + cor

- [x] Criar hook `useProfile()` para consumo do endpoint (AC: 1)
  - [x] Criar `frontend/src/hooks/use-profile.ts`
  - [x] Implementar fetch via `apiRequest<UserProfile>("/api/v1/users/me/profile")`
  - [x] Gerenciar estados: `data`, `isLoading`, `error`
  - [x] Expor funcao `reload()` para refresh manual

- [x] Criar pagina `/profile` (AC: 1, 2, 3, 4, 5, 7, 8)
  - [x] Criar `frontend/src/app/(auth)/profile/page.tsx`
  - [x] Secao hero: nome do usuario com avatar (inicial), badge de nivel com cor, email e role
  - [x] Secao assessment: exibir todas as respostas com labels descritivos em cards ou lista estruturada
  - [x] Secao conta: data de assessment, status de termos, informacoes de plano
  - [x] Estado vazio: se `assessmentCompleted === false`, exibir mensagem e CTA para completar assessment
  - [x] Skeleton loading enquanto dados carregam
  - [x] Layout responsivo seguindo design system OpenCapital

- [x] Adicionar link de perfil na navegacao (AC: 6)
  - [x] No header desktop: adicionar user avatar clicavel que leva para `/profile` (ou integrar ao user pill existente)
  - [x] No mobile drawer: adicionar item de navegacao "Meu Perfil"
  - [x] Manter o link para `/profile` ativo visualmente quando na rota

## Dev Notes

### Contexto do Desenvolvedor

- O backend ja tem o endpoint `GET /api/v1/users/me/profile` funcional (story 1.6), retornando:
  ```
  user_name, investment_profile, investment_mode, experience_years,
  risk_tolerance_level, market_knowledge, trader_level,
  assessment_completed, assessment_completed_at,
  education_profile_level, mission_profile_level
  ```
- O frontend NAO tem nenhum tipo, hook ou pagina de perfil — tudo precisa ser criado.
- O header foi recentemente redesenhado (`app-header.tsx`) com user pill e mobile drawer. O link de perfil deve ser integrado a esses elementos.
- NAO ha necessidade de endpoint de edicao (PUT) nesta story — a edicao de perfil pode ser uma story futura.
- Os dados do assessment sao read-only apos submissao (idempotencia no backend).

### Requisitos Tecnicos

- **Endpoint existente**: `GET /api/v1/users/me/profile` — nao precisa de alteracao backend.
- **Naming**: Backend retorna `snake_case`, frontend converte para `camelCase` via interceptor existente em `api-client.ts`.
- **Campos do assessment e seus valores possiveis**:
  - `investmentProfile`: `preservacao` | `equilibrado` | `crescimento`
  - `investmentMode`: `curto_prazo` | `medio_prazo` | `longo_prazo`
  - `experienceYears`: `0_1` | `2_5` | `6_plus`
  - `riskToleranceLevel`: `baixo` | `medio` | `alto`
  - `marketKnowledge`: `basico` | `intermediario` | `avancado`
- **Trader levels e cores sugeridas**:
  - `iniciante` → tom suave (caution/amarelo)
  - `intermediario` → tom medio (info/azul)
  - `avancado` → tom forte (profit/verde)

### Conformidade Arquitetural

- Frontend NUNCA escreve diretamente no Firestore — consumo via API REST apenas.
- Pagina criada em `frontend/src/app/(auth)/profile/page.tsx` dentro do grupo autenticado.
- Hook em `frontend/src/hooks/use-profile.ts`, tipos em `frontend/src/lib/profile.ts`.
- Usar `apiRequest` de `@/lib/api-client` para fetch.
- Componentes UI do `@/components/ui/` (Card, Badge, Skeleton).
- Design system OpenCapital: cores primarias, gradientes, animacoes `capital-reveal` e `stagger-children`.

### Requisitos de Bibliotecas e Frameworks

- Next.js 16 com App Router — pagina `"use client"` para consumo de hook.
- shadcn/ui: `Card`, `Badge`, `Skeleton` ja existentes.
- Lucide React para icones.
- Nenhuma biblioteca nova necessaria.

### Requisitos de Estrutura de Arquivos

- **Novos arquivos**:
  - `frontend/src/app/(auth)/profile/page.tsx`
  - `frontend/src/hooks/use-profile.ts`
  - `frontend/src/lib/profile.ts`
- **Arquivos a modificar**:
  - `frontend/src/components/app-header.tsx` (adicionar link de perfil)

### Requisitos de Testes

- Tipo `UserProfile` deve ser consistente com resposta do backend (validacao em tempo de compilacao via TypeScript).
- Pagina de perfil deve renderizar sem erro quando `assessmentCompleted` e `false` (estado vazio).
- Pagina de perfil deve exibir dados corretamente quando perfil esta completo.
- Helpers de formatacao devem converter valores brutos para labels descritivos em pt-BR.

### Previous Story Intelligence

- Story 1.6 implementou:
  - Endpoint `GET /api/v1/users/me/profile` retornando 11 campos do perfil.
  - Endpoint `POST /api/v1/users/me/assessment` com classificacao deterministica.
  - Wizard de assessment no onboarding com 6 perguntas.
  - Guard de rotas para assessment pendente.
- Story 1.5 implementou:
  - Termos de uso e consentimento LGPD.
  - Endpoint de onboarding-status.
- Aprendizados:
  - Interceptor `camelCase` ↔ `snake_case` funciona automaticamente no `apiRequest`.
  - Padroes de hook: usar `useCallback` para fetch, `useState` para estados, `useEffect` para trigger inicial.
  - Design system OpenCapital ja esta em uso no dashboard e header.

### Git Intelligence Summary

- Commits recentes relevantes:
  - `da0ba6a` feat(ui): redesign dashboard page and navigation header — redesenhou header com user pill e mobile drawer.
  - `9a5d3dd` feat(feedback): add flow result feedback — exemplo de hook com fetch + estados.
  - `5a28ac5` feat(agents): rewrite agent provider to ADK protocol — padroes de tipos e hooks.
- Implicacoes:
  - O header ja tem user pill com avatar e nome — link de perfil pode ser adicionado como clique nesse pill.
  - Mobile drawer ja tem secao de usuario com avatar — adicionar "Meu Perfil" ali.

### Latest Tech Information

- Next.js 16 App Router: paginas `"use client"` em grupos de rota `(auth)` seguem o padrao existente.
- shadcn/ui: Card, Badge, Skeleton estao todos disponiveis e documentados no projeto.
- Nao ha necessidade de pesquisa web adicional — stack inteiramente conhecida.

### Project Context Reference

- `_bmad-output/planning-artifacts/epics.md` (Epic 1, FRs 5-6)
- `_bmad-output/planning-artifacts/architecture.md` (patterns, boundaries, naming)
- `_bmad-output/planning-artifacts/prd.md` (FR5: assessment classifica nivel, FR6: ambiente baseado no assessment)
- `_bmad-output/implementation-artifacts/1-6-assessment-de-nivel-e-configuracao-do-ambiente.md` (endpoint e dados existentes)
- `frontend/src/components/app-header.tsx` (navegacao atual com user pill)
- `backend/app/services/user_service.py` (metodo `get_profile()`)
- `backend/app/api/v1/users_router.py` (endpoint `GET /api/v1/users/me/profile`)

### Story Completion Status

- Status: `ready-for-dev`
- Nota: Story e puramente frontend — nenhuma alteracao backend necessaria. O endpoint `GET /api/v1/users/me/profile` ja retorna todos os dados necessarios.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic-1]
- [Source: _bmad-output/implementation-artifacts/1-6-assessment-de-nivel-e-configuracao-do-ambiente.md]
- [Source: backend/app/services/user_service.py#get_profile]
- [Source: backend/app/api/v1/users_router.py#GET-profile]
- [Source: frontend/src/components/app-header.tsx]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

- Story implementada via workflow `bmad-bmm-dev-story`
- Validacoes: `npx tsc --noEmit`, `npx next build`, `npx vitest run` (28 files, 90 tests — all pass)

### Completion Notes List

- Criados tipos TypeScript `UserProfile` e `TraderLevel` com mapeamento completo dos 11 campos do endpoint.
- Criados 6 helpers de formatacao + `getTraderLevelConfig` com cores por nivel (caution/info/profit).
- Hook `useProfile()` com fetch, estados de loading/error, e funcao `reload()`.
- Pagina `/profile` com design OpenCapital: hero com avatar gradient + glow, badge de nivel colorido, cards de assessment com labels descritivos, secao de conta, estado vazio com CTA para assessment.
- User pill no header desktop agora e clicavel (Link para `/profile`) com estado ativo visual.
- Mobile drawer tem "Meu Perfil" com icone User e estado ativo.
- 7 testes unitarios para helpers de formatacao em `profile.test.ts`.
- Zero alteracoes backend — story puramente frontend.

### File List

- frontend/src/lib/profile.ts (new)
- frontend/src/lib/profile.test.ts (new)
- frontend/src/hooks/use-profile.ts (new)
- frontend/src/app/(auth)/profile/page.tsx (new)
- frontend/src/components/app-header.tsx (modified)
- _bmad-output/implementation-artifacts/1-7-pagina-de-perfil-e-visualizacao-de-assessment.md (modified)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)

## Change Log

- 2026-03-10: Story 1.7 implementada — pagina de perfil com visualizacao de assessment, tipos, hook, testes e navegacao integrada.
