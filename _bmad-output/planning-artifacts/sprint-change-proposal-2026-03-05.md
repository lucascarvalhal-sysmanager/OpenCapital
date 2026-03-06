# Sprint Change Proposal - Simplificacao e Robustez da Plataforma

**Data:** 2026-03-05
**Autor:** Alex (facilitado por agente SM)
**Status:** Aprovado
**Classificacao de Escopo:** MAJOR

---

## 1. Resumo do Problema

### Problema
Mudanca estrategica para simplificacao e robustez da plataforma. O PRD foi atualizado pelo agente PM no dia 2026-03-03 com as seguintes mudancas:

1. **Desacoplamento de agentes** - Plataforma apenas consome agentes; criacao e provisionamento sao responsabilidade de time externo dedicado
2. **Migracao Firebase** - Auth (Firebase Auth com custom claims) e banco de dados (Firestore) substituem PostgreSQL/Cloud SQL e JWT custom
3. **Remocao Redis** - Eliminacao de Cloud Memorystore (Redis) da arquitetura
4. **Epicos 4 e 5 movidos para Phase 2** - Modos de Operacao (autonomo/guiado) e Aprendizado Individual Adaptativo saem do MVP
5. **Educacao redefinida** - Videos gravados via Panda Video (API), transmissao ao vivo via Zoom, organizacao por assuntos/categorias

### Contexto
- Sprint de 1 semana, dia 3 de 7
- Implementacao ja em curso com a nova stack (Firebase)
- PRD atualizado, mas Architecture, Epics e UX Design permanecem desalinhados
- Motivacao: manter escopo viavel dentro do timeline

### Evidencia
Comparacao direta entre PRD atualizado e demais artefatos. O campo `editHistory` do PRD confirma as mudancas realizadas em 2026-03-03.

---

## 2. Analise de Impacto

### Impacto nos Epicos

| Epico (antes) | Epico (depois) | Nome | Impacto |
|---------------|----------------|------|---------|
| Epic 1 | Epic 1 | Fundacao, Auth & Onboarding | CRITICO - reescrever stories (Firebase Auth + Firestore) |
| Epic 2 | Epic 2 | Dashboard de Performance & Historico | MEDIO - ajustar referencias de storage e agentes |
| Epic 3 | Epic 3 | Registry de Agentes & Conectividade | CRITICO - reestruturar (remover stories 3.3-3.7 de agentes especificos) |
| Epic 4 | REMOVIDO | ~~Modos de Operacao~~ | Movido para Phase 2 |
| Epic 5 | REMOVIDO | ~~Aprendizado Adaptativo~~ | Movido para Phase 2 |
| Epic 6 | Epic 4 | Educacao Integrada | MEDIO - redefinir educacao (Panda Video + Zoom), renumerar |
| Epic 7 | Epic 5 | Gamificacao & Engajamento | MINIMO - renumerar |
| Epic 8 | Epic 6 | Painel do Operador | BAIXO - ajustar referencia "alimentam agentes" para Phase 2 |
| Epic 9 | Epic 7 | Painel Admin | BAIXO - CRUD agentes agora e registry info |
| Epic 10 | Epic 8 | Suporte & Comunicacao | MINIMO - renumerar |

**MVP: 10 epicos -> 8 epicos.** Reducao significativa de escopo.

### Impacto nos Artefatos

| Artefato | % Impactado | Severidade |
|----------|-------------|------------|
| **Architecture** | ~70% | CRITICO - reescrita de Data, Auth, Infra, Patterns, Structure |
| **Epics** | ~50% | CRITICO - remocao de epicos + reescrita de stories |
| **UX Design** | ~15% | IMPORTANTE - ajustar referencias a funcionalidades Phase 2 |
| **PRD** | ~5% | Atualizar secao de Educacao (Panda Video + Zoom) |

### Conflitos Tecnicos Detalhados (Architecture)

| Area | Architecture (atual) | PRD (atualizado) |
|------|---------------------|-----------------|
| Database | PostgreSQL (Cloud SQL) + SQLModel + Alembic | Firebase Firestore |
| Cache | Redis (Cloud Memorystore 7.2) | Removido |
| Auth | JWT custom (python-jose) + refresh tokens | Firebase Auth + custom claims |
| ORM | SQLModel + migrations | Firestore SDK + Pydantic (validacao) |
| Agents workspace | `agents/` com 5 ADK agents no monorepo | Removido - agentes sao externos |
| Rate limiting | Redis-based | Cloud Armor ou middleware in-memory |
| Health check | DB + Redis + Agent Engine | Firestore + Agent Engine |
| Infrastructure | Cloud SQL + Memorystore + GCS | Firestore + Firebase Auth + GCS |
| Starter template | 3 starters (Next.js + FastAPI + ADK) | 2 starters (Next.js + FastAPI) |

### Conflitos UX Design

| Referencia | Conflito |
|-----------|----------|
| "5 agentes de IA, 2 modos de operacao" | Agentes especificos e modos sao Phase 2 |
| "modo autonomo", "modo guiado" | Phase 2 |
| "aprendizado individual adaptativo" | Phase 2 |
| Paginas dedicadas por agente (AgentPage) | Simplificar para registry/catalogo no MVP |
| Componentes TradeRecommendation, NarrativeSummary | Manter como infraestrutura pronta, sem dados reais no MVP |

---

## 3. Abordagem Recomendada

### Decisao: Ajuste Direto nos Artefatos

A revisao de MVP ja foi feita (PRD atualizado). Agora precisamos de ajuste direto nos 3 artefatos desalinhados.

### Justificativa
- PRD e fonte de verdade e ja esta correto
- Implementacao ja segue a nova stack - documentos devem refletir realidade
- Simplificacao reduz risco de timeline e aumenta robustez
- MVP mantem valor sem agentes operacionais (educacao, gamificacao, dashboard)

### Esforco e Risco

| Aspecto | Avaliacao |
|---------|-----------|
| Esforco total | Alto (reescrita de 2 artefatos + ajustes em 1) |
| Risco | Medio (risco de inconsistencia se feita com pressa) |
| Timeline | Nao impacta implementacao - docs sao atualizados em paralelo |

### Alternativas Descartadas
- **Rollback:** Nao se aplica - decisao estrategica correta
- **Manter docs antigos:** Inaceitavel - geraria drift permanente entre docs e codigo

---

## 4. Propostas de Mudanca Detalhadas

### Proposta 1: Remover Epics 4 e 5 do MVP [APROVADA]
- Epics 4 (Modos de Operacao) e 5 (Aprendizado Adaptativo) movidos para Phase 2
- Todas as stories correspondentes (4.1-4.3, 5.1-5.4) removidas
- Epicos renumerados: 6->4, 7->5, 8->6, 9->7, 10->8
- FR Coverage Map: FR12-FR19 (antigos FR16-FR23) marcados como Phase 2

### Proposta 2: Reestruturar Epic 3 [APROVADA]
- Renomear para "Registry de Agentes & Infraestrutura de Conectividade"
- Remover stories 3.3-3.7 (agentes especificos: analise tecnica, fluxo, estatistica, execucao, risco)
- Manter: 3.1 (Registry), 3.2 (Conectividade Agent Engine), 3.8->3.3 (Auditoria/Feedback)
- FRs cobertos: FR7-FR11 (alinhado com PRD)

### Proposta 3: Reescrever Stories Epic 1 [APROVADA]
- Story 1.1: Monorepo 3->2 workspaces, SQLModel->Firestore SDK, remover Redis, remover ADK
- Story 1.2: Conta no Firebase Auth + Firestore, custom claims, remover senha manual
- Story 1.3: Firebase Auth SDK em vez de JWT custom, RBAC via custom claims
- Story 1.4: Firebase Auth revoga tokens nativamente
- Story 1.6: Remover referencias a "modo autonomo/guiado default"
- Story 1.7: Firestore queries para exportacao

### Proposta 4: Ajustar Stories Epic 2 [APROVADA]
- Story 2.2: Campo "agente responsavel" opcional (agentes Phase 2)
- Story 2.4: WebSocket nativo FastAPI, dados do operador no MVP (agentes Phase 2)

### Proposta 5: Ajustar Epics 8->6 e 9->7 [APROVADA]
- Epic 6 (Operador): FR46 "alimentam agentes" -> "disponivel para consumo futuro (Phase 2)"
- Epic 7 (Admin): CRUD de agentes agora e registry info, nao agentes reais

### Proposta 6: Atualizar Requirements Inventory e FR Coverage Map [APROVADA]
- FRs de agentes: FR7-FR15 (antigos, 9 FRs) -> FR7-FR11 (novos, 5 FRs)
- Additional Requirements: atualizar stack (Firebase, remover Redis/PostgreSQL/ADK)
- NFRs afetados: NFR9 e NFR34 (JWT -> Firebase Auth)

### Proposta 7: Reescrita Architecture [APROVADA]
- Starter Template: 3->2 workspaces
- Data Architecture: PostgreSQL->Firestore, remover Redis, SQLModel->Pydantic
- Auth & Security: JWT custom->Firebase Auth, custom claims
- Infrastructure: remover Cloud SQL e Memorystore
- Implementation Patterns: ajustar models, structure, naming
- Project Structure: remover `agents/`, `alembic/`, `core/redis.py`

### Proposta 8: Ajustar UX Design [APROVADA]
- Executive Summary: remover referencias a modos e aprendizado adaptativo
- Target Users: ajustar descricoes de personas (remover modo autonomo/guiado)
- Key Design Challenges: simplificar para registry + conectividade
- Critical Success Moments: marcar interacao com agentes como Phase 2
- Componentes: AgentPage, TradeRecommendation, NarrativeSummary mantidos como infraestrutura pronta

### Proposta 9: Redefinir Educacao Integrada (Panda Video + Zoom) [APROVADA]
- **PRD:** Atualizar FR25-FR31 para refletir nova estrutura de educacao
  - Videos gravados hospedados no Panda Video, organizados por assuntos/categorias (tipo YouTube)
  - Integracao via API Panda Video (listar, organizar, embed player)
  - Transmissao ao vivo via Zoom (link/embed, nao streaming proprio)
  - Grade da semana para aulas ao vivo mantida
  - Biblioteca de materiais (PDFs, planilhas) mantida
  - Conteudo filtrado por nivel (iniciante/intermediario/avancado)
- **PRD Integration Requirements:** Substituir "Plataforma de aulas ao vivo (iFrame)" por "Panda Video (API) + Zoom (live)"
- **Architecture:** Adicionar integracao Panda Video API + Zoom como dependencias
- **Epics:** Reescrever stories do Epic 4 (Educacao) para Panda Video + Zoom
- **UX Design:** Ajustar secao de educacao para biblioteca de videos por categorias

---

## 5. Handoff de Implementacao

### Classificacao de Escopo: MAJOR

### Responsabilidades

| Papel | Acao |
|-------|------|
| **Agente Architect** | Reescrever Architecture (Data, Auth, Infra, Patterns, Structure) |
| **Agente SM/PM** | Reestruturar Epics (remover 4/5, renumerar, reescrever stories) |
| **Agente UX Designer** | Ajustar UX Design (referencias Phase 2) |
| **Agente Dev** | Continuar implementacao com base no PRD atualizado |

### Sequencia Recomendada
1. Architecture primeiro (define padroes tecnicos que stories referenciam)
2. Epics em paralelo ou logo apos (stories precisam dos padroes da architecture)
3. UX por ultimo (ajustes menores)

### Criterios de Sucesso
- Todos os artefatos (PRD, Architecture, Epics, UX) consistentes entre si
- Nenhuma referencia a PostgreSQL, Redis, JWT custom, agents/ workspace nos docs MVP
- Educacao reflete Panda Video (API) + Zoom (live) em todos os artefatos
- Epicos 4 e 5 (antigos) claramente marcados como Phase 2
- Numeracao de epicos sequencial (1-8)
- Implementation pode prosseguir sem ambiguidade sobre stack ou escopo
