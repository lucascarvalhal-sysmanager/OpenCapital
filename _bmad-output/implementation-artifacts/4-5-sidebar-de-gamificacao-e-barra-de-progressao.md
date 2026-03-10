# Story 4.5: Sidebar de Gamificacao e Barra de Progressao

Status: review

## Story

As a trader,
I want ver minha progressao de XP, rank, streak e missoes em uma sidebar persistente,
So that eu acompanhe meu progresso em qualquer pagina da plataforma.

## Acceptance Criteria

1. **AC1 — hook de gamificacao**: `useGamification()` hook em `frontend/src/hooks/use-gamification.ts` busca dados de `GET /api/v1/gamification/me`, `GET /api/v1/gamification/missions?type=daily`, e `POST /api/v1/gamification/check-streak` via `apiRequest`. Retorna profile (xp, rank, progressao), streak, missoes diarias, e loading/error states.
2. **AC2 — sidebar de gamificacao**: Componente `GamificationSidebar` renderiza na pagina do dashboard como secao lateral com: rank atual, barra de XP com progressao percentual, streak com icone de fogo, e lista de missoes diarias com status (pendente/completa).
3. **AC3 — barra de progressao XP**: Componente `XpBar` exibe barra visual com: XP atual / XP do proximo rank, porcentagem de progressao, label do rank atual e proximo rank. Cores distintas por rank.
4. **AC4 — streak tracker**: Componente `StreakTracker` exibe icone de fogo com contador de dias consecutivos. Chama `check-streak` ao montar para atualizar streak.
5. **AC5 — missoes diarias**: Componente `DailyMissions` exibe lista de missoes ativas do dia com titulo, XP reward, e badge de status (completa/pendente). Trader pode marcar missao como completa via botao que chama `POST /api/v1/gamification/missions/{missionId}/complete`.
6. **AC6 — integracao no dashboard**: Sidebar de gamificacao aparece no dashboard do trader, integrada ao grid existente de 3 colunas (coluna direita). Responsiva — colapsa em telas menores.

## BDD Scenarios

```gherkin
Scenario: Sidebar exibe perfil gamificado
  Given um trader autenticado no dashboard
  When a pagina carrega
  Then sidebar exibe rank atual, barra de XP com progressao, e streak
  And dados vem da API /api/v1/gamification/me

Scenario: Barra de XP mostra progressao
  Given trader com 150 XP, rank "Analista", proximo rank em 500 XP
  When sidebar renderiza
  Then barra de XP exibe 150/500, progressao de 12.5%, labels "Analista" e "Estrategista"

Scenario: Streak tracker exibe dias consecutivos
  Given trader com streak de 5 dias
  When sidebar renderiza
  Then icone de fogo com "5" e exibido
  And check-streak e chamado ao montar para atualizar

Scenario: Missoes diarias listadas com status
  Given missoes diarias ativas no sistema
  When sidebar renderiza
  Then missoes sao listadas com titulo, XP reward, e badge pendente/completa
  And missoes completas tem badge verde

Scenario: Trader completa missao
  Given missao diaria pendente "Login diario"
  When trader clica no botao de completar
  Then API POST /missions/{id}/complete e chamada
  And missao atualiza para status "completa"
  And XP do perfil e atualizado
```

## Tasks / Subtasks

- [x] Task 1: Criar hook useGamification (AC: 1)
  - [x] 1.1 Criar `frontend/src/hooks/use-gamification.ts`
  - [x] 1.2 Buscar profile via `GET /api/v1/gamification/me`
  - [x] 1.3 Buscar missoes via `GET /api/v1/gamification/missions?type=daily`
  - [x] 1.4 Chamar `POST /api/v1/gamification/check-streak` ao montar
  - [x] 1.5 Expor funcao `completeMission(missionId)` via `POST /api/v1/gamification/missions/{id}/complete`
  - [x] 1.6 Retornar: profile, streak, missions, isLoading, error, completeMission, reload

- [x] Task 2: Criar componente XpBar (AC: 3)
  - [x] 2.1 Criar `frontend/src/components/gamification/XpBar.tsx`
  - [x] 2.2 Barra de progresso visual com fill animado
  - [x] 2.3 Labels: XP atual, XP do proximo rank, rank atual, proximo rank
  - [x] 2.4 Porcentagem de progressao exibida

- [x] Task 3: Criar componente StreakTracker (AC: 4)
  - [x] 3.1 Criar `frontend/src/components/gamification/StreakTracker.tsx`
  - [x] 3.2 Icone de fogo (lucide-react `Flame`) com contador
  - [x] 3.3 Visual diferenciado para streak alto (>= 7 dias)

- [x] Task 4: Criar componente DailyMissions (AC: 5)
  - [x] 4.1 Criar `frontend/src/components/gamification/DailyMissions.tsx`
  - [x] 4.2 Lista de missoes com titulo, XP reward, badge de status
  - [x] 4.3 Botao "Completar" que chama completeMission do hook
  - [x] 4.4 Estado loading no botao durante chamada API
  - [x] 4.5 Badge verde para missoes completas, badge muted para pendentes

- [x] Task 5: Criar componente GamificationSidebar (AC: 2)
  - [x] 5.1 Criar `frontend/src/components/gamification/GamificationSidebar.tsx`
  - [x] 5.2 Compor XpBar, StreakTracker, DailyMissions em layout vertical
  - [x] 5.3 Skeleton loading state enquanto dados carregam
  - [x] 5.4 Error state com botao de retry

- [x] Task 6: Integrar no dashboard (AC: 6)
  - [x] 6.1 Importar GamificationSidebar no dashboard page
  - [x] 6.2 Adicionar na coluna direita do grid existente (abaixo de "Seus dados")
  - [x] 6.3 Garantir responsividade — colapsa abaixo do conteudo principal em telas menores

## Dev Notes

### Decisoes de Arquitetura

- **Hook dedicado useGamification**: Seguir pattern do `useDashboard` — hook customizado que encapsula chamadas API e gerencia state. Usar `apiRequest` do `lib/api-client.ts` (ja lida com auth token).
- **Componentes em `components/gamification/`**: Seguir pattern existente de diretorio por dominio (dashboard/, agents/, education/).
- **Chamadas via API REST**: Frontend NUNCA escreve no Firestore diretamente. Toda interacao via API REST (padrao do projeto).
- **check-streak ao montar**: Chamar `POST /check-streak` uma vez ao montar o hook para garantir que o streak esta atualizado. Nao chamar em loop.
- **Sem real-time (MVP)**: Nao usar Firebase onSnapshot para gamificacao. Dados carregam ao montar e atualizam ao completar missao. Pode evoluir para real-time futuramente.
- **Responsividade**: Grid do dashboard ja usa `lg:grid-cols-3`. Sidebar de gamificacao entra na coluna direita, colapsando naturalmente em mobile.

### Frontend Patterns (do projeto existente)

**API calls:**
```typescript
import { apiRequest } from "@/lib/api-client";
const data = await apiRequest<ResponseType>("/api/v1/gamification/me");
```

**Hook pattern (referencia: use-dashboard.ts):**
```typescript
"use client";
import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "@/lib/api-client";

export function useGamification() {
  const [profile, setProfile] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  // ...fetch on mount, expose reload
}
```

**Component pattern:**
- `"use client"` no topo (client components)
- Lucide icons: `import { Flame, Trophy, Target } from "lucide-react"`
- shadcn/ui: `Card`, `Badge`, `Button`, `Skeleton`, `Progress`
- Tailwind classes: `text-data`, `text-h3`, `text-muted-foreground`, `bg-card`, `border-border`
- Custom CSS: `texture-dot-grid`, `animate-capital-reveal`

**Dashboard layout (referencia: dashboard/page.tsx):**
```tsx
<div className="grid gap-6 lg:grid-cols-3">
  <div className="lg:col-span-2">...</div>
  <div className="space-y-6">
    {/* Sidebar items */}
    <GamificationSidebar />
  </div>
</div>
```

### API Endpoints (backend ja implementado)

| Endpoint | Metodo | Descricao |
|----------|--------|-----------|
| `/api/v1/gamification/me` | GET | Perfil: xp, rank, next_rank_threshold, xp_to_next_rank, rank_progress_pct |
| `/api/v1/gamification/missions?type=daily` | GET | Missoes ativas com progresso do trader |
| `/api/v1/gamification/check-streak` | POST | Atualiza e retorna streak: streak, streak_updated, streak_last_date |
| `/api/v1/gamification/missions/{id}/complete` | POST | Completa missao, retorna xp_earned |
| `/api/v1/gamification/leaderboard` | GET | Leaderboard semanal (futuro — nao nesta story) |

### API Response Shapes (camelCase aliases)

```typescript
// GET /gamification/me
type GamificationProfile = {
  xp: number;
  rank: string;           // "Trader" | "Analista" | "Estrategista" | "Mestre"
  nextRankThreshold: number | null;
  xpToNextRank: number;
  rankProgressPct: number;
};

// GET /gamification/missions?type=daily
type Mission = {
  id: string;
  title: string;
  description: string;
  xpReward: number;
  type: string;
  isActive: boolean;
  progress: {
    completed: boolean;
    completedAt: string | null;
    xpEarned: number;
  };
};

// POST /gamification/check-streak
type StreakResponse = {
  streak: number;
  streakUpdated: boolean;
  streakLastDate: string;
};

// POST /gamification/missions/{id}/complete
type CompleteMissionResponse = {
  alreadyCompleted: boolean;
  missionId: string;
  xpEarned: number;
  xpResult: { xpTotal: number; rank: string; rankUp: boolean };
};
```

**IMPORTANTE**: O backend usa `ConfigDict(alias_generator=to_camel, populate_by_name=True)`, entao as respostas da API chegam em **camelCase**. O `apiRequest` retorna `payload.data`, entao os campos ja vem camelCase.

### Rank Visual Mapping

Cores por rank para a barra de XP:
- **Trader**: default/neutral
- **Analista**: blue/info
- **Estrategista**: amber/warning
- **Mestre**: purple/premium

### Previous Story Intelligence (4.1 + 4.2 + 4.3)

- Backend completo: GamificationService com award_xp, get_profile, check_streak, list_missions, complete_mission, leaderboard
- Routers registrados em main.py, endpoints funcionais
- 290 testes backend passando
- Schemas Pydantic com camelCase aliases — respostas da API em camelCase
- Frontend nao tem NADA de gamificacao ainda — esta story cria tudo do zero

### Convencoes Frontend (do projeto existente)

- `"use client"` em client components
- Imports com `@/` alias (configurado no tsconfig)
- shadcn/ui para componentes base (Card, Badge, Button, Skeleton, etc.)
- lucide-react para icons
- Tailwind CSS 4.1 com tokens customizados
- `cn()` utility de `@/lib/utils` para merge de classes
- Estado: `useState` + `useCallback` + `useEffect` (sem TanStack Query ainda neste projeto)
- Auth: `useAuthStore` do Zustand para uid/role

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 4 - Story 4.5]
- [Source: _bmad-output/planning-artifacts/architecture.md#Frontend Architecture (lines 285-295)]
- [Source: _bmad-output/planning-artifacts/architecture.md#Frontend Component Tree (lines 509-518)]
- [Source: _bmad-output/planning-artifacts/prd.md#FR23 evolucao rank/XP, FR34 streak visual, FR35 missoes diarias]
- [Source: frontend/src/hooks/use-dashboard.ts — hook pattern reference]
- [Source: frontend/src/lib/api-client.ts — API call pattern]
- [Source: frontend/src/app/(auth)/dashboard/page.tsx — dashboard layout reference]
- [Source: frontend/src/app/(auth)/layout.tsx — auth layout]
- [Source: frontend/src/components/dashboard/ — component organization pattern]
- [Source: _bmad-output/implementation-artifacts/4-3-desafios-semanais-e-leaderboard.md — backend endpoints]

## Dev Agent Record

### Agent Model Used
Claude Opus 4.6

### Debug Log References
N/A — no blocking issues during implementation.

### Completion Notes List
- Created `useGamification` hook with parallel API calls (Promise.all for profile, missions, check-streak) and `completeMission` function with optimistic local state update
- Created `XpBar` component with animated progress bar, rank colors (Trader=neutral, Analista=blue, Estrategista=amber, Mestre=purple), XP labels and next rank indicator
- Created `StreakTracker` component with Flame icon, day counter, and visual differentiation for hot streaks (>= 7 days)
- Created `DailyMissions` component with mission list, XP badges, complete button with loading spinner, and completed state with green styling + strikethrough
- Created `GamificationSidebar` composed component with skeleton loading, error state with retry, and vertical layout
- Integrated GamificationSidebar in dashboard right column above compact performance card
- TypeScript: 0 errors, ESLint: 0 new errors (only pre-existing warnings)
- Backend: 290 tests passing, 0 regressions

### File List
- `frontend/src/hooks/use-gamification.ts` (new — gamification hook with types)
- `frontend/src/components/gamification/XpBar.tsx` (new — XP progress bar)
- `frontend/src/components/gamification/StreakTracker.tsx` (new — streak display)
- `frontend/src/components/gamification/DailyMissions.tsx` (new — mission list with complete)
- `frontend/src/components/gamification/GamificationSidebar.tsx` (new — composed sidebar)
- `frontend/src/app/(auth)/dashboard/page.tsx` (modified — added GamificationSidebar import and render)
