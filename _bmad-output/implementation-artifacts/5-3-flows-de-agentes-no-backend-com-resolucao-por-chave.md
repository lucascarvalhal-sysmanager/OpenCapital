# Story 5.3: Flows de Agentes no Backend com Resolucao por Chave

Status: ready-for-dev

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a plataforma,
I want executar flows especificos por agente no backend,
so that o agente de IA participe do processo sem expor sua URL diretamente ao frontend.

## Acceptance Criteria

1. **Given** uma request para um agente especifico
   **When** o backend inicia o fluxo
   **Then** o fluxo resolve a chave do endpoint correspondente ao `slug` do agente
   **And** busca o valor configurado no cadastro administrativo
   **And** usa esse endpoint para chamar o agente externo

2. **Given** um fluxo que precisa de etapas adicionais
   **When** o agente e executado
   **Then** o backend pode validar input, buscar dados auxiliares, chamar o agente e pos-processar a resposta antes de retornar ao frontend

3. **Given** um endpoint nao configurado ou indisponivel
   **When** o backend tenta executar o fluxo
   **Then** resposta 503 e retornada ao frontend com mensagem orientativa
   **And** fallback UI e exibido sem afetar os demais agentes

## Tasks / Subtasks

- [ ] Criar catalogo de flows suportados no backend (AC: 1, 2, 3)
  - [ ] Criar modulo dedicado, ex.: `backend/app/services/agent_flows/catalog.py`
  - [ ] Mapear `slug -> config_key -> flow_handler`
  - [ ] Garantir que apenas slugs suportados pelo codigo possam ser executados

- [ ] Implementar resolucao de endpoint por chave (AC: 1, 3)
  - [ ] Criar service/utilitario para ler a chave cadastrada pelo admin
  - [ ] Resolver o endpoint antes da execucao do flow
  - [ ] Tratar chave ausente como indisponibilidade operacional do agente

- [ ] Refatorar `agent_service.py` para orquestracao de fluxo, nao chat generico (AC: 1, 2)
  - [ ] Remover a premissa de provider universal centrado em conversa
  - [ ] Permitir etapas do tipo: validar input, enriquecer dados, chamar agente, pos-processar resultado, auditar
  - [ ] Definir contrato de saida tipado por flow

- [ ] Definir primeiros flows suportados (AC: 2)
  - [ ] `image-analysis`
  - [ ] `portfolio`
  - [ ] `news`
  - [ ] Para cada um, deixar claro onde o agente remoto entra no processo

- [ ] Expor rotas backend por agente ou por dispatcher controlado (AC: 1, 2, 3)
  - [ ] Escolher um destes modelos e manter consistencia:
    - `POST /api/v1/agents/{slug}/run`
    - ou routers dedicados por agente sob `/api/v1/agents/`
  - [ ] Documentar contrato e erros por fluxo

- [ ] Testes automatizados (AC: 1, 2, 3)
  - [ ] Execucao com chave resolvida corretamente
  - [ ] Falha quando chave nao existe
  - [ ] Falha quando slug nao suportado
  - [ ] Pos-processamento especifico por flow coberto

## Dev Notes

### Story Foundation

- O backend agora e o orquestrador do processo completo.
- O agente remoto deixa de ser o centro do design e vira uma etapa interna do flow.
- Cada agente suportado deve ter um `slug` estavel, uma `config_key` e um `flow_handler` correspondente.

### Technical Requirements

- Nao expor URL de runtime no frontend.
- Resolver a URL via cadastro administrativo key/value.
- O contrato do backend deve ser desenhado por pagina/flow, nao por chat universal.
- `slug` invalido deve retornar 404 funcional.
- endpoint ausente deve retornar 503 orientativo.

### Architecture Compliance

- Backend continua sendo facade/BFF.
- Manter logs estruturados, `AppException`, RBAC e isolamento por fluxo.
- Reusar `httpx`/`tenacity` onde ja fizer sentido, sem reintroduzir dependencias do Agent Engine.
- Evitar acoplamento com `AgentChat`, sessoes ou WebSocket como premissa arquitetural.

### Library / Framework Requirements

- Backend: FastAPI, httpx, tenacity, Firebase Admin SDK.
- Seguir estrutura existente de `router -> service -> schema`.
- Se houver provider helper reaproveitavel, ele deve ser subordinado ao flow, nao o contrario.

### File Structure Requirements

- Revisar/alterar:
  - `backend/app/services/agent_service.py`
  - `backend/app/services/agent_provider.py`
  - `backend/app/api/v1/agent_runtime_router.py`
  - `backend/app/api/v1/agents_router.py`
- Adicionar:
  - `backend/app/services/agent_flows/`
  - `backend/app/services/agent_config_service.py` ou equivalente para resolucao key/value

### Testing Requirements

- Cobrir pelo menos:
  - fluxo com endpoint resolvido
  - chave ausente
  - slug nao suportado
  - erro do runtime remoto
  - pos-processamento especifico por agente

### Previous Story Intelligence

- O trabalho recente em `agent_provider.py` e `agent_service.py` reflete a arquitetura anterior.
- O que pode ser reaproveitado:
  - cliente HTTP e resiliencia
  - tratamento de erros estruturados
- O que precisa ser descartado como premissa:
  - runtime metadata no admin
  - envelope universal centrado em conversa
  - sessoes/chat como estrutura principal

### Git Intelligence Summary

Commits recentes relevantes:
- `5a28ac5` feat(agents): rewrite agent provider to ADK protocol and add runtime metadata
- `b6b1a18` feat(admin): add runtime metadata fields to agent registry CRUD

Insight acionavel:
- Existe base tecnica para chamadas remotas e tratamento de erro, mas a orquestracao precisa ser redesenhada por fluxo.

### Project Context Reference

- Arquivo `project-context.md` nao encontrado no workspace durante esta execucao.
- Contexto derivado de `epics.md`, `architecture.md`, `prd.md` e codigo atual de `agent_service.py`/`agent_provider.py`.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-5.3-Flows-de-Agentes-no-Backend-com-Resolucao-por-Chave]
- [Source: _bmad-output/planning-artifacts/architecture.md#Service-Boundaries-Backend]
- [Source: _bmad-output/planning-artifacts/architecture.md#Integration-Points]
- [Source: backend/app/services/agent_service.py]
- [Source: backend/app/services/agent_provider.py]

## Story Completion Status

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Story rebaselined para backend orquestrar flows especificos por agente com resolucao de endpoint por chave.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Story regenerada apos a troca de abordagem para paginas especificas por agente.

### Completion Notes List

- O agente remoto virou uma etapa interna do flow.
- O backend passa a resolver endpoint por chave e nao por metadata ampla.

### File List

- _bmad-output/implementation-artifacts/5-3-flows-de-agentes-no-backend-com-resolucao-por-chave.md
