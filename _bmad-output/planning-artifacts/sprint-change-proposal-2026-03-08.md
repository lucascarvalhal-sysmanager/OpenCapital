# Sprint Change Proposal - 2026-03-08

## 1. Issue Summary

### Trigger
- Story gatilho: `5.5 - WebSocket para Paginas de Agentes`
- Contexto: durante a adequacao da tela de agentes, foi confirmado que a integracao nao sera mais com `Google Agent Engine`, mas com APIs dos agentes em `Cloud Run`.

### Core Problem
- O desenho atual assume um modelo unico de `chat + sessao + WebSocket + Agent Engine`.
- O produto agora precisa suportar dois tipos reais de agente:
  - `conversation`: fluxo conversacional, com ou sem streaming
  - `action`: execucao pontual que retorna `markdown` ou `structured_json`
- O cadastro administrativo atual tambem esta insuficiente: ele so modela `engine_endpoint`, sem metadados para dirigir transporte, UX, sessao e renderizacao.

### Evidence
- `PRD`, `Architecture`, `Epic 5` e a story `5.5` citam explicitamente `Agent Engine` e `WebSocket` como caminho principal.
- A implementacao atual continua acoplada a isso:
  - frontend: `AgentChat`, `use-websocket`, paginas `/agents` e `/agents/[id]`
  - backend: `agents_ws_router.py`, `agent_service.py`
  - admin: `AdminAgentPayload`, `AdminAgentRegistryService`, `AgentFormDialog`
- A especificacao UX tambem assume principalmente interacao conversacional/streaming e nao define como apresentar `structured_json`.

## 2. Impact Analysis

### 2.1 Epic Impact

#### Epic 5
Status: `afetada diretamente`

Conclusao:
- A `Epic 5` continua valida como objetivo de negocio.
- Ela nao pode mais ser concluida com o desenho originalmente planejado.
- Precisa ser redefinida de:
  - `Registry de Agentes de IA & Infraestrutura`
- Para:
  - `Registry de Agentes, Runtime Abstraction e Experiencias de Interacao`

Impacto por historia:
- `5.1`: precisa deixar de ser apenas catalogo + pagina futura e passar a suportar workspace real por agente.
- `5.2`: precisa expandir o CRUD admin para cadastrar metadados de runtime e UX.
- `5.3`: precisa ser substituida de `Infraestrutura Agent Engine` para `Agent Runtime Provider via Cloud Run`.
- `5.4`: precisa normalizar auditoria para `conversation` e `action`, nao apenas recomendacoes de chat.
- `5.5`: precisa ser redefinida de `WebSocket universal` para `dual interaction modes + on-demand streaming`.
- `5.7`: nova historia recomendada para `renderer registry` de resultados estruturados.

#### Outros epicos afetados

`Epic 2`
- `Story 2.3` passa a depender de um contrato canonico de recomendacao/resultado para calcular acertividade e status sem assumir chat.

`Epic 6`
- Nao precisa mudar de objetivo, mas o consumo futuro dos dados pelos agentes deve depender do novo runtime canonico, nao de `Agent Engine`.

`Epic 8`
- `Story 8.2` precisa considerar historico de `conversation` e `action` ao consultar `audit_logs` e `recommendations`.

### 2.2 Artifact Conflicts

#### PRD
Conflitos identificados:
- referencia direta a `Google Agent Engine`
- stack de IA ancorada em `ADK + Agent Engine`
- MVP descreve `infraestrutura pronta para consumo dos agentes` com viés de provider unico
- CRUD admin nao explicita metadados de runtime

Impacto:
- O objetivo do MVP continua viavel.
- O PRD precisa trocar o acoplamento de provider por uma abstracao de runtime de agentes consumidos pela plataforma.

#### Architecture
Conflitos identificados:
- `REST + WebSocket nativo FastAPI` como padrao para agentes
- `Backend <-> Agent Engine via SDK Python`
- NFR de escalabilidade ancorado em `milhares de WebSockets`
- fluxo de dados `Trader -> agente (WebSocket) -> agent_service -> Agent Engine SDK`
- `agent_service` definido como unica camada que fala com `Agent Engine`
- schema de mensagens focado em `agent_thinking`, `agent_response`, `agent_error`

Impacto:
- A arquitetura precisa migrar para `backend facade + provider abstraction`.
- `WebSocket` deixa de ser transporte padrao e vira opcional.
- Precisamos de envelope canonico para `conversation` e `action`.
- O modelo de `agent_configs` precisa crescer.

#### UX Design
Conflitos identificados:
- forte presuncao de experiencia conversacional/streaming
- `AgentPage` descrita como combinacao de modo proativo + conversacional
- `AgentCRUD` pouco detalhado para runtime metadata
- ausencia de padrao para `structured_json`

Impacto:
- UX precisa declarar dois shells:
  - `ConversationalAgentView`
  - `ActionAgentView`
- JSON estruturado precisa de `renderer registry`, com fallback controlado.
- O admin precisa conseguir cadastrar metadados sem transformar o formulario em uma tela tecnica hostil.

#### Artefatos secundarios
Afetados:
- `_bmad-output/implementation-artifacts/5-5-websocket-para-paginas-de-agentes.md`
- estrategia de testes frontend/backend
- observabilidade do backend para chamadas por agente em Cloud Run
- CI/CD e configuracao de ambiente para endpoints/timeouts por agente

### 2.3 Path Forward Evaluation

#### Option 1: Direct Adjustment
Viabilidade: `Sim`

- Descricao: ajustar `Epic 5` e artefatos relacionados, substituindo a premissa `Agent Engine/WebSocket` por `Agent Runtime Abstraction`.
- Effort: `High`
- Risk: `Medium`

Vantagens:
- preserva objetivo do MVP
- evita retrabalho total
- corrige a modelagem estrutural agora, antes de proliferar `if/else por agente`

Riscos:
- exige refactor backend + frontend + admin
- precisa atualizar backlog e criterios de aceite

#### Option 2: Potential Rollback
Viabilidade: `Nao`

- Descricao: reverter o trabalho recente de chat/ws e recomecar do zero
- Effort: `High`
- Risk: `High`

Motivo para rejeicao:
- parte relevante da base atual ainda e reutilizavel
- rollback total gera perda de momentum sem reduzir de fato a complexidade estrutural
- o problema nao e apenas codigo: e a abstracao

#### Option 3: PRD MVP Review
Viabilidade: `Nao`

- Descricao: reduzir MVP para um unico tipo de agente
- Effort: `Medium`
- Risk: `High`

Motivo para rejeicao:
- o requisito de coexistencia `conversation + action` ja e conhecido
- postergar isso criaria arquitetura errada no core do produto

#### Recommended Path
Selecionado: `Hybrid`

Composicao:
- base em `Option 1`
- com descontinuacao seletiva do modelo `ws-first`

Rationale:
- corrige a premissa arquitetural sem invalidar o MVP
- atende performance ao evitar conexoes persistentes desnecessarias
- permite crescimento sem acoplamento por agente
- mantem o backend como BFF, centralizando auth, contrato, auditoria e resiliencia

## 3. Recommended Approach

### Decisoes estruturais
- Backend permanece `facade/BFF`
- Frontend nao integra com Cloud Run por agente diretamente
- Cada agente passa a declarar metadados operacionais no registry:
  - `interaction_mode`: `conversation | action`
  - `transport_mode`: `request_response | stream`
  - `result_mode`: `markdown | structured_json`
  - `renderer_key`: `string | null`
  - `supports_session`: `boolean`
  - `input_schema`: `json schema | null`
  - `runtime_endpoint`: `string`

### Contrato canonico
Adotar envelope unico de execucao:

```ts
type AgentExecutionEnvelope = {
  agent_id: string;
  interaction_mode: "conversation" | "action";
  transport_mode: "request_response" | "stream";
  session_id?: string | null;
  messages?: Array<{
    role: "user" | "assistant" | "system";
    parts: Array<{ type: "text" | "image" | "json"; data: unknown }>;
  }>;
  result?: {
    kind: "markdown" | "structured_json";
    renderer_key?: string | null;
    data: unknown;
  };
  error?: {
    code: string;
    detail: string;
  };
};
```

### Diretrizes de performance
- nao abrir stream no mount por padrao
- `action` usa `POST` simples
- `conversation` usa stream apenas se `transport_mode=stream`
- sessao so existe quando `supports_session=true`
- carregamento de sessoes e lazy ao selecionar o agente
- renderizacao de JSON sempre por `renderer_key`, sem heuristica ad-hoc

## 4. Detailed Change Proposals

### 4.1 Stories / Epics

#### Story 5.1
Section: `Acceptance Criteria`

OLD:
```md
**Given** um trader clicando em um agente
**When** o trader acessa `/agents/{id}`
**Then** pagina dedicada exibe detalhes completos do agente: nome, descricao, tipo, mercados, configuracoes, status
**And** espaco para interacao futura (quando agentes estiverem operacionais)
**And** componentes: AgentCard, AgentPage
```

NEW:
```md
**Given** um trader autenticado em `/agents`
**When** o trader seleciona um agente na lista lateral
**Then** a area principal carrega a experiencia apropriada ao agente conforme `interaction_mode`
**And** agentes `conversation` carregam a conversa existente do usuario, se houver, ou criam nova sessao sob demanda
**And** agentes `action` exibem formulario e painel de resultado sem exigir sessao
**And** a tela reutiliza os metadados do registry para icone, descricao, status e modo de interacao
**And** componentes: AgentWorkspace, ConversationalAgentView, ActionAgentView
```

Rationale:
- o workspace ja deixou de ser apenas catalogo
- a historia precisa refletir a experiencia real e o novo modelo dual

#### Story 5.2
Section: `Acceptance Criteria`

OLD:
```md
**Then** formulario aceita: nome, descricao, tipo, mercados[], status, engineEndpoint, config{}
```

NEW:
```md
**Then** formulario aceita: nome, descricao, tipo, mercados[], status, runtimeEndpoint, interactionMode, transportMode, resultMode, rendererKey, supportsSession, inputSchema, config{}
**And** validacoes impedem combinacoes invalidas, como `supportsSession=true` para agentes `action` sem contexto conversacional
**And** o admin consegue visualizar claramente qual experiencia sera entregue ao trader
```

Rationale:
- o CRUD admin precisa deixar de ser um cadastro de endpoint e passar a dirigir runtime e UX

#### Story 5.3
Section: `Title` e `Acceptance Criteria`

OLD:
```md
### Story 5.3: Infraestrutura Agent Engine

**Given** a camada de integracao implementada em `agent_service.py`
**When** uma chamada ao Agent Engine e feita
**Then** SDK Python (google-cloud-aiplatform) e utilizado para comunicacao
**And** circuit breaker implementado via tenacity (3 retries, backoff exponencial)
```

NEW:
```md
### Story 5.3: Agent Runtime Provider via Cloud Run

**Given** a camada de integracao implementada em `agent_service.py`
**When** um agente e executado
**Then** `agent_service` seleciona um provider interno baseado no metadata do agente
**And** `CloudRunAgentProvider` faz a chamada HTTP para o runtime configurado
**And** timeout, retry, circuit breaker e observabilidade sao aplicados por agente
**And** o frontend nunca consome a API do agente diretamente
**And** a resposta e normalizada em um envelope canonico unico
```

Rationale:
- muda a responsabilidade do backend de `SDK wrapper` para `runtime abstraction`

#### Story 5.4
Section: `Acceptance Criteria`

OLD:
```md
**Then** log e criado na colecao `audit_logs/{logId}` com: userId, agentId, action, inputData, decision, justification, result, timestamp, requestId
```

NEW:
```md
**Then** log e criado na colecao `audit_logs/{logId}` com: userId, agentId, interactionMode, resultMode, inputData, normalizedResult, timestamp, requestId
**And** logs suportam tanto execucoes conversacionais quanto agentes de acao
**And** feedback continua disponivel para outputs recomendacionais, independentemente do modo de interacao
```

Rationale:
- `audit_logs` precisa sustentar dashboard, suporte e analise sem depender de chat

#### Story 5.5
Section: `Title` e `Acceptance Criteria`

OLD:
```md
### Story 5.5: WebSocket para Paginas de Agentes

**Then** conexao WebSocket e estabelecida em `ws://api/v1/agents/{id}/stream`
**And** mensagens seguem formato JSON: `{type, payload}` (agent_thinking, agent_response, agent_error)
```

NEW:
```md
### Story 5.5: Dual Interaction Modes para Paginas de Agentes

**Given** um trader autenticado em uma tela de agente
**When** o agente possui `interaction_mode=conversation`
**Then** a UI renderiza uma experiencia conversacional
**And** stream e aberto apenas quando `transport_mode=stream`
**And** sessoes sao carregadas apenas se `supports_session=true`

**Given** um trader autenticado em uma tela de agente
**When** o agente possui `interaction_mode=action`
**Then** a UI renderiza formulario baseado em `input_schema`
**And** a execucao acontece via request/response, sem stream obrigatorio
**And** o resultado e exibido como `markdown` ou `structured_json` conforme metadata
```

Rationale:
- remove o acoplamento `ws-first`
- corrige a modelagem de interacao e melhora performance

#### New Story 5.7
Section: `New Story`

NEW:
```md
### Story 5.7: Renderer Registry para Resultados Estruturados

As a trader,
I want visualizar resultados estruturados dos agentes de forma clara,
So that eu entenda o output sem precisar interpretar JSON bruto.

**Acceptance Criteria:**

**Given** uma resposta com `result_mode=structured_json`
**When** o frontend recebe `renderer_key` suportado
**Then** o resultado e exibido com componente registrado especifico

**Given** uma resposta com `renderer_key` desconhecido
**When** o frontend nao encontra renderer especializado
**Then** fallback `JsonFallbackCard` e exibido sem quebrar a experiencia

**Given** multiplos agentes compartilham o mesmo tipo de output
**When** usam o mesmo `renderer_key`
**Then** a interface permanece consistente e reutilizavel
```

Rationale:
- evita proliferacao de renderizacao ad-hoc
- protege UX e performance

### 4.2 PRD

#### PRD - MVP / Capabilities
Section: `MVP — Plataforma + Infraestrutura de Agentes (Phase 1)`

OLD:
```md
2. Registry de agentes de IA — cadastro, visualizacao e gerenciamento de agentes provisionados no Agent Engine.
3. Infraestrutura de comunicacao com Agent Engine — camada de integracao pronta (circuit breaker, timeout, retry, logs) para quando agentes estiverem operacionais
```

NEW:
```md
2. Registry de agentes de IA — cadastro, visualizacao e gerenciamento de agentes consumidos pela plataforma, com metadados de runtime e experiencia
3. Infraestrutura de runtime de agentes — camada de integracao via backend facade para agentes expostos por APIs em Cloud Run, com timeout, retry, circuit breaker, logs e contrato canonico
```

Rationale:
- o PRD deve descrever a capacidade do produto, nao o provider anterior

#### PRD - Requirements Overview
Section: `Requirements Overview / Implicacoes arquiteturais`

OLD:
```md
- Agentes de IA consumidos (nao construidos) — plataforma precisa de registry + camada de integracao com Agent Engine
```

NEW:
```md
- Agentes de IA consumidos (nao construidos) — plataforma precisa de registry + camada de abstracao de runtime para consumir agentes expostos por APIs externas, preservando contrato e UX consistentes
```

Rationale:
- remove dependencia de um unico provider e preserva o requisito de consumo

### 4.3 Architecture

#### Architecture - Critical Decisions
Section: `Decision Priority Analysis`

OLD:
```md
- API: REST (FastAPI) + WebSocket nativo FastAPI
- Backend <-> Agent Engine via SDK Python
```

NEW:
```md
- API: REST (FastAPI) + streaming opcional sob demanda para agentes conversacionais
- Backend <-> Agent runtimes via provider abstraction (`CloudRunAgentProvider` como implementacao inicial)
```

Rationale:
- a decisao arquitetural precisa refletir transporte e provider reais

#### Architecture - WebSocket Messages
Section: `WebSocket Messages (agentes)`

OLD:
```md
{"type": "agent_thinking", "payload": {"agent_id": "id", "status": "processing"}}
{"type": "agent_response", "payload": {"agent_id": "id", "content": "...", "confidence": 0.73}}
{"type": "agent_error", "payload": {"agent_id": "id", "code": "TIMEOUT", "detail": "..."}}
```

NEW:
```md
Agent execution usa envelope canonico com `interaction_mode`, `transport_mode`, `messages`, `result` e `error`.
Streaming passa a ser opcional e aplicavel apenas quando o agente assim declarar em metadata.
```

Rationale:
- `type + payload` isolado nao cobre `action` com `structured_json`

#### Architecture - Service Boundaries
Section: `Service Boundaries (Backend)`

OLD:
```md
- `agent_service` -> Unica camada que fala com Agent Engine SDK (circuit breaker aqui)
```

NEW:
```md
- `agent_service` -> Unica camada que executa agentes via providers internos e normaliza respostas
- `cloud_run_agent_provider` -> Implementacao inicial para chamadas HTTP/stream em runtimes de agentes no Cloud Run
```

Rationale:
- explicita o boundary correto

#### Architecture - Data Flow
Section: `Data Flow`

OLD:
```md
Trader -> agente (WebSocket) -> agent_service -> Agent Engine SDK -> response -> audit_logs -> dashboard
```

NEW:
```md
Trader -> tela de agente -> backend facade -> provider do runtime -> envelope canonico -> audit_logs -> dashboard/suporte
```

Rationale:
- o fluxo precisa refletir a abstracao nova

### 4.4 UX Design

#### UX - Agentes de IA
Section: `Interacao com agente`

OLD:
```md
- Modo proativo: selecao de ativo -> analise automatica em cards
- Modo conversacional: pergunta em linguagem natural -> resposta streaming
```

NEW:
```md
- Modo `conversation`: timeline de mensagens, input livre e stream opcional
- Modo `action`: formulario guiado por schema e painel de resultado
- Resultados `structured_json` sao exibidos por renderer especializado; fallback padrao disponivel
```

Rationale:
- substitui o recorte conceitual antigo por um modelo implementavel

#### UX - AdminPanel
Section: `AgentCRUD`

OLD:
```md
AgentCRUD: Formulario para cadastro/edicao de agentes (nome, descricao, tipo, capabilities, configuracoes, status)
```

NEW:
```md
AgentCRUD: Formulario para cadastro/edicao de agentes com identidade visual, metadata de runtime (`interaction_mode`, `transport_mode`, `result_mode`, `renderer_key`, `supports_session`, `input_schema`, `runtime_endpoint`), capacidades e configuracoes
```

Rationale:
- a tela administrativa precisa refletir o novo contrato do registry

#### UX - Real-time Patterns
Section: `Real-time Patterns`

OLD:
```md
WebSocket (paginas de agentes):
- Indicador visual de conexao ativa
- Reconnect automatico com banner "Reconectando..."
- Streaming de respostas
```

NEW:
```md
Streaming sob demanda (agentes conversacionais):
- Indicador visual de processamento/conexao apenas quando o agente usa stream
- Reconexao automatica apenas para agentes com transporte streaming
- Agentes `action` priorizam resposta deterministica sem conexao persistente
```

Rationale:
- preserva feedback imediato sem impor custo global de conexao

## 5. PRD MVP Impact and High-Level Action Plan

### MVP Impact
- `MVP permanece viavel`
- `Nao ha reducao de escopo funcional de negocio`
- `Ha mudanca arquitetural e de backlog dentro do dominio de agentes`

### High-Level Action Plan
1. Atualizar `Epic 5`, `Story 5.2`, `Story 5.3`, `Story 5.4`, `Story 5.5` e adicionar `Story 5.7`
2. Atualizar `PRD`, `Architecture` e `UX Design` com a abstracao de runtime e dual UI modes
3. Refatorar schema de `agent_configs` e tela admin
4. Implementar provider `CloudRunAgentProvider` e envelope canonico no backend
5. Separar frontend em `ConversationalAgentView` e `ActionAgentView`
6. Criar `renderer registry` para `structured_json`
7. Ajustar auditoria, dashboard e suporte para o novo envelope
8. Atualizar testes, observabilidade e documentacao operacional

### Dependencies and Sequencing
Sequencia recomendada:
1. Arquitetura e backlog
2. Schema/admin registry
3. Backend runtime abstraction
4. Frontend dual views
5. Renderer registry
6. Auditoria/dashboard/suporte

## 6. Agent Handoff Plan

### Scope Classification
- Classificacao: `Moderate`

### Handoffs

`Product Owner / Scrum Master`
- atualizar backlog da `Epic 5`
- inserir `Story 5.7`
- resequenciar implementacao da `Epic 5`

`Product Manager / Architect`
- atualizar PRD, Architecture e UX em seus trechos afetados
- validar que o novo contrato sustenta `conversation` e `action` sem degradacao futura

`Development Team`
- executar o refactor backend/frontend/admin
- manter retrocompatibilidade suficiente durante migracao
- proteger performance evitando `WebSocket` universal

`QA`
- cobrir cenarios:
  - agente conversacional com sessao
  - agente conversacional sem sessao
  - agente action com markdown
  - agente action com structured_json
  - renderer_key ausente/nao suportado

## 7. Checklist Status

### Section 1 - Understand the Trigger and Context
- `[x] 1.1` Story gatilho identificada: `5.5`
- `[x] 1.2` Problema central definido
- `[x] 1.3` Evidencias coletadas em documentos e codigo

### Section 2 - Epic Impact Assessment
- `[x] 2.1` Epic atual avaliada
- `[x] 2.2` Mudancas de epic identificadas
- `[x] 2.3` Impacto em epicos futuros identificado
- `[x] 2.4` Necessidade de nova historia identificada (`5.6`)
- `[x] 2.5` Necessidade de resequenciamento identificada

### Section 3 - Artifact Conflict and Impact Analysis
- `[x] 3.1` Conflitos no PRD identificados
- `[x] 3.2` Conflitos de arquitetura identificados
- `[x] 3.3` Conflitos de UX identificados
- `[x] 3.4` Artefatos secundarios identificados

### Section 4 - Path Forward Evaluation
- `[x] 4.1` Direct Adjustment avaliado
- `[x] 4.2` Rollback avaliado
- `[x] 4.3` MVP review avaliado
- `[x] 4.4` Caminho recomendado selecionado: `Hybrid`
