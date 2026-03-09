---
stepsCompleted: [step-01-validate-prerequisites, step-02-design-epics, step-03-create-stories, step-04-final-validation]
status: complete
completedAt: '2026-03-05'
inputDocuments: [prd.md, architecture.md]
---

# ai-finance-app - Epic Breakdown

## Overview

Este documento fornece o breakdown completo de epicos e historias para o ai-finance-app, decompondo os requisitos do PRD e Architecture em historias implementaveis. Stack Firebase (Auth + Firestore + Storage), monorepo 2 workspaces (Next.js 16 + FastAPI), deploy Cloud Run.

## Requirements Inventory

### Functional Requirements

**Onboarding & Autenticacao:**
FR1: Conta criada automaticamente via webhook de compra do Hotmart
FR2: Acesso com credenciais recebidas por email
FR3: Acesso revogado automaticamente via webhook cancelamento/vencimento
FR4: Aceite obrigatorio de termos de uso e disclaimer de risco antes do primeiro acesso
FR5: Assessment inicial classifica nivel (iniciante/intermediario/avancado)
FR6: Ambiente configurado automaticamente baseado no assessment

**Registry e Infraestrutura de Agentes de IA:**
FR7: Plataforma exibe registry de agentes de IA cadastrados, com status, descricao, tipo e mercados suportados
FR8: Admin cadastra, edita, ativa/desativa e remove informacoes de agentes no registry, incluindo metadata de runtime
FR9: Infraestrutura de execucao de agentes pronta (timeout, retry, circuit breaker, logs, contrato canonico)
FR10: Logs de todas as recomendacoes com timestamp, input data, decisao, justificativa e resultado
FR11: Feedback do trader sobre qualidade das recomendacoes (infraestrutura pronta)

**Dashboard & Performance:**
FR20: Dashboard com comparativo de carteira vs CDI
FR21: Taxa de acertividade das recomendacoes dos agentes (dados disponiveis quando agentes operarem)
FR22: Historico de operacoes e resultados
FR23: Evolucao de nivel/rank do trader com barra de progressao e XP
FR24: Dados em tempo real ou request/response nas paginas de interacao com agentes, conforme metadata do agente

**Educacao Integrada:**
FR25: Trader acessa aulas ao vivo via Zoom (link/embed) durante horario programado
FR26: Trader acessa videos gravados via Panda Video, organizados por assuntos e categorias
FR27: Trader visualiza grade da semana com todas as aulas ao vivo programadas
FR28: Trader acessa biblioteca de materiais (PDFs, planilhas Excel) para download
FR29: Admin configura conteudo educacional por nivel do trader
FR30: Admin cadastra, edita e remove aulas ao vivo (Zoom) e gerencia videos gravados (Panda Video API)
FR31: Admin faz upload e gerencia materiais da biblioteca (PDFs, planilhas)

**Gamificacao:**
FR32: Trader acumula XP ao completar acoes na plataforma
FR33: Trader progride em ranks baseado em XP acumulado
FR34: Trader mantem streak de dias consecutivos de acesso com indicador visual
FR35: Trader recebe missoes diarias com recompensas de XP
FR36: Trader recebe desafios semanais com recompensas maiores de XP
FR37: Trader visualiza ranking semanal (leaderboard) com posicao entre os Top 50
FR38: Admin configura missoes diarias, desafios semanais e regras de XP

**Input de Dados Operacionais:**
FR39: Operador insere resultados do bot Nelogica via formulario dedicado
FR40: Validacao de dados inseridos (valores, ativos, timestamps)
FR41: Dados integrados nos dashboards de todos os traders
FR42: Dados disponiveis para consumo futuro pelos agentes (Phase 2)

**Painel Administrativo:**
FR43: Admin gerencia catalogo de cursos e produtos
FR44: Dashboard de metricas (MRR, churn, assinantes, engajamento, DAU/MAU)
FR45: Alertas quando metricas atingem limites criticos
FR46: Visualizacao e gestao de usuarios

**Suporte & Acesso:**
FR47: Chat de suporte embeddado
FR48: Suporte acessa historico de operacoes e recomendacoes do trader
FR49: Status de atualizacao de dados visivel ao trader
FR50: RBAC com 4 roles (trader, operador, admin, suporte) via Firebase Auth custom claims
FR51: Consentimento explicito para coleta de dados (LGPD)
FR52: Direito de exclusao de dados pessoais (LGPD)
FR53: Portabilidade de dados (LGPD)
FR54: Criptografia de dados financeiros em transito e em repouso

Nota: FR12-FR19 sao Phase 2 (requerem agentes operacionais) e NAO estao incluidos neste breakdown.

### NonFunctional Requirements

NFR1: First Contentful Paint < 2s
NFR2: Time to Interactive < 4s
NFR3: Carregamento dashboard < 3s
NFR4: Streaming latencia < 500ms quando aplicavel
NFR5: API responses (CRUD, auth) < 1s
NFR6: Lighthouse score > 70
NFR7: Paginas de agentes com indicador de progresso obrigatorio (latencia variavel)
NFR8: TLS 1.3 em transito, AES-256 em repouso para dados financeiros
NFR9: Firebase Auth com tokens gerenciados e custom claims para RBAC
NFR10: RBAC 4 roles com permissoes estritamente segregadas
NFR11: Logs imutaveis de recomendacoes dos agentes e acoes administrativas
NFR12: LGPD — consentimento, exclusao, portabilidade, politica de retencao
NFR13: Webhooks Hotmart — validacao de assinatura HMAC
NFR14: Rate limiting, CSRF, XSS prevention, validacao de input
NFR15: Isolamento — dados financeiros individuais nunca expostos a outros usuarios
NFR16: Capacidade inicial 10.000 usuarios simultaneos
NFR17: Arquitetura suporta 10x sem redesign
NFR18: Firestore com design de colecoes otimizado para crescimento
NFR19: Uptime 99.9%
NFR20: Zero data loss — replicacao e backup obrigatorios
NFR21: Failover automatico, health checks
NFR22: Degradacao graciosa — agente indisponivel nao afeta os demais
NFR23: WCAG 2.1 nivel A
NFR24: Desktop experiencia primaria, tablet funcional, mobile desejavel

### Additional Requirements

**Da Architecture:**
- Starter template: Monorepo 2 workspaces (Next.js 16 + shadcn/ui + FastAPI + Firebase Admin SDK)
- Firebase setup: Auth + Firestore + Storage + Security Rules + Emulators
- CI/CD: GitHub Actions -> Cloud Run (2 servicos: frontend + backend)
- Ambientes: DEV + PROD (projetos Firebase separados)
- Health check endpoint: /api/v1/health
- CORS policy: FastAPI CORSMiddleware
- Firestore composite indexes (firestore.indexes.json)
- Logging estruturado (structlog JSON -> Cloud Logging)
- Secrets via Google Secret Manager
- Firebase Storage para PDFs e planilhas
- Interceptor snake_case <-> camelCase no frontend
- Error boundaries por secao no frontend
- API response wrapper padronizado em todas as respostas
- Pydantic v2 para schemas de request/response
- TanStack Query para server state, Firebase onSnapshot para real-time, Zustand para client state
- Backend NUNCA bypassa: audit_service para logs, RBAC em todo endpoint
- Frontend NUNCA escreve diretamente no Firestore — sempre via API REST

### FR Coverage Map

| FR | Epic | Descricao |
|----|------|-----------|
| FR1 | Epic 1 | Conta via webhook Hotmart |
| FR2 | Epic 1 | Acesso com credenciais |
| FR3 | Epic 1 | Revogacao via webhook |
| FR4 | Epic 1 | Aceite termos obrigatorio |
| FR5 | Epic 1 | Assessment de nivel |
| FR6 | Epic 1 | Ambiente baseado no assessment |
| FR7 | Epic 5 | Registry de agentes |
| FR8 | Epic 5 | Admin CRUD agentes + metadata de runtime |
| FR9 | Epic 5 | Runtime de agentes |
| FR10 | Epic 5 | Audit logs recomendacoes |
| FR11 | Epic 5 | Feedback trader |
| FR20 | Epic 2 | Dashboard vs CDI |
| FR21 | Epic 2 | Acertividade agentes |
| FR22 | Epic 2 | Historico operacoes |
| FR23 | Epic 4 | Evolucao rank/XP |
| FR24 | Epic 5 | Streaming ou request/response agentes |
| FR25 | Epic 3 | Aulas ao vivo Zoom |
| FR26 | Epic 3 | Videos Panda Video |
| FR27 | Epic 3 | Grade da semana |
| FR28 | Epic 3 | Biblioteca materiais |
| FR29 | Epic 3 | Config conteudo por nivel |
| FR30 | Epic 3 | Admin CRUD educacao |
| FR31 | Epic 3 | Admin biblioteca |
| FR32 | Epic 4 | XP por acoes |
| FR33 | Epic 4 | Ranks |
| FR34 | Epic 4 | Streaks |
| FR35 | Epic 4 | Missoes diarias |
| FR36 | Epic 4 | Desafios semanais |
| FR37 | Epic 4 | Leaderboard |
| FR38 | Epic 4 | Admin config gamificacao |
| FR39 | Epic 6 | Input Nelogica |
| FR40 | Epic 6 | Validacao dados |
| FR41 | Epic 6 | Integracao dashboards |
| FR42 | Epic 6 | Dados para agentes |
| FR43 | Epic 7 | Catalogo cursos |
| FR44 | Epic 7 | Metricas negocio |
| FR45 | Epic 7 | Alertas criticos |
| FR46 | Epic 7 | Gestao usuarios |
| FR47 | Epic 8 | Chat suporte |
| FR48 | Epic 8 | Historico trader |
| FR49 | Epic 2 | Status atualizacao |
| FR50 | Epic 1 | RBAC 4 roles |
| FR51 | Epic 8 | Consentimento LGPD |
| FR52 | Epic 8 | Exclusao dados |
| FR53 | Epic 8 | Portabilidade dados |
| FR54 | Epic 1 | Criptografia |

Cobertura: 42/42 FRs mapeados.

## Epic List

### Epic 1: Fundacao, Autenticacao & Onboarding
Usuarios podem se cadastrar via Hotmart, acessar a plataforma com Firebase Auth, aceitar termos de uso, completar o assessment de nivel e ter acesso baseado em role (RBAC).
**FRs cobertos:** FR1, FR2, FR3, FR4, FR5, FR6, FR50, FR54

### Epic 2: Dashboard do Trader & Performance
Traders podem visualizar o desempenho da carteira com comparativo vs CDI, historico de operacoes e status de atualizacao de dados.
**FRs cobertos:** FR20, FR21, FR22, FR49

### Epic 3: Educacao Integrada
Traders podem assistir aulas ao vivo via Zoom, videos gravados via Panda Video, visualizar a grade semanal e fazer download de materiais. Admins gerenciam todo o conteudo educacional.
**FRs cobertos:** FR25, FR26, FR27, FR28, FR29, FR30, FR31

### Epic 4: Gamificacao
Traders acumulam XP, progridem em ranks, mantem streaks, completam missoes diarias e desafios semanais, e competem no leaderboard semanal.
**FRs cobertos:** FR23, FR32, FR33, FR34, FR35, FR36, FR37, FR38

### Epic 5: Registry de Agentes, Runtime Abstraction & Experiencias de Interacao
Traders exploram o ecossistema de agentes de IA e interagem com agentes conversacionais ou action. Admins cadastram agentes com metadata de runtime no registry. Backend normaliza a execucao via runtimes externos. Auditoria, feedback e observabilidade permanecem consistentes.
**FRs cobertos:** FR7, FR8, FR9, FR10, FR11, FR24

### Epic 6: Input de Dados Operacionais
Operador insere resultados das operacoes do bot Nelogica via formulario dedicado com validacao. Dados alimentam automaticamente os dashboards de todos os traders.
**FRs cobertos:** FR39, FR40, FR41, FR42

### Epic 7: Painel Administrativo & Metricas
Admins gerenciam catalogo de cursos/produtos, visualizam metricas de negocio, recebem alertas criticos e gerenciam usuarios.
**FRs cobertos:** FR43, FR44, FR45, FR46

### Epic 8: Suporte, LGPD & Compliance
Traders acessam chat de suporte embeddado. Suporte visualiza historico do trader. Conformidade LGPD com consentimento, exclusao e portabilidade.
**FRs cobertos:** FR47, FR48, FR51, FR52, FR53

---

## Epic 1: Fundacao, Autenticacao & Onboarding

Usuarios podem se cadastrar via Hotmart, acessar a plataforma com Firebase Auth, aceitar termos de uso, completar o assessment de nivel e ter acesso baseado em role (RBAC).

### Story 1.1: Setup do Projeto e Infraestrutura Base

As a desenvolvedor,
I want inicializar o monorepo com frontend (Next.js 16 + shadcn/ui) e backend (FastAPI + Firebase Admin SDK) com toda a configuracao base,
So that a equipe tenha a fundacao tecnica pronta para desenvolvimento de todas as features.

**Acceptance Criteria:**

**Given** o repositorio vazio
**When** o setup e executado
**Then** o frontend Next.js 16 com App Router, TypeScript, Tailwind CSS 4 e shadcn/ui esta inicializado em `frontend/`
**And** o backend FastAPI com Firebase Admin SDK esta inicializado em `backend/`
**And** Firebase project esta configurado com Auth, Firestore e Storage habilitados
**And** `firebase/firestore.rules` com security rules basicas (usuarios leem apenas seus dados)
**And** `firebase/storage.rules` com regras basicas de acesso
**And** `.env.example` existe em ambos os workspaces com todas as variaveis necessarias
**And** Dockerfiles existem para frontend e backend
**And** endpoint `GET /api/v1/health` retorna status 200 com timestamp
**And** FastAPI CORSMiddleware configurado com origin do frontend
**And** middleware de request_id e logging estruturado (structlog JSON) configurado
**And** API response wrapper padronizado (`{data, meta}` para sucesso, `{error, meta}` para erro) implementado
**And** Pydantic v2 configurado para schemas de request/response
**And** `firebase/firestore.indexes.json` criado (vazio, pronto para indices compostos)
**And** Firebase Emulators configurados para dev local (Auth + Firestore + Storage)

### Story 1.2: CI/CD e Deploy Cloud Run

As a desenvolvedor,
I want pipelines de CI/CD automatizados via GitHub Actions para deploy no Cloud Run,
So that cada push na main faca build, teste e deploy automatico dos dois servicos.

**Acceptance Criteria:**

**Given** codigo commitado na branch main
**When** push e feito
**Then** GitHub Action `frontend-ci-cd.yml` executa: lint, build Next.js, Docker build, deploy no Cloud Run (frontend)
**And** GitHub Action `backend-ci-cd.yml` executa: lint, pytest, Docker build, deploy no Cloud Run (backend)
**And** ambientes DEV e PROD estao configurados com projetos Firebase separados
**And** secrets (Firebase credentials, Hotmart keys, Panda Video API key) estao no Google Secret Manager
**And** Cloud Run services estao configurados com HTTPS automatico
**And** `infra/cloud-run/frontend-service.yaml` e `backend-service.yaml` existem
**And** `infra/scripts/deploy-frontend.sh` e `deploy-backend.sh` existem
**And** deploy rules do Firebase (firestore.rules, storage.rules) estao incluidas no pipeline

### Story 1.3: Autenticacao Firebase e RBAC

As a usuario da plataforma,
I want fazer login com minhas credenciais e ter acesso baseado no meu role,
So that eu acesse apenas as funcionalidades permitidas para meu perfil.

**Acceptance Criteria:**

**Given** um usuario com conta criada no Firebase Auth
**When** o usuario acessa a pagina de login
**Then** o formulario de login aceita email e senha
**And** Firebase JS SDK autentica o usuario e retorna ID token com custom claims (role)
**And** `onAuthStateChanged` listener mantem estado sincronizado no frontend
**And** auth store (Zustand) armazena user e role
**And** middleware Next.js redireciona usuarios nao autenticados para `/login`
**And** layout `(auth)/` protege rotas de trader
**And** layout `(operator)/` protege rotas de operador (role: operador)
**And** layout `(admin)/` protege rotas de admin (role: admin)
**And** backend `deps.py` implementa `get_current_user` e `require_role` via Firebase Admin SDK
**And** todo endpoint backend verifica ID token no header Authorization
**And** custom claims suportam 4 roles: trader, operador, admin, suporte
**And** usuario com subscription cancelada recebe 403 ao tentar acessar
**And** tela de troca de senha obrigatoria no primeiro login esta implementada em `/onboarding/password`
**And** rate limiting esta configurado no middleware FastAPI (por IP + por usuario)
**And** protecoes CSRF e XSS estao ativas

### Story 1.4: Webhooks Hotmart - Provisionamento e Revogacao

As a comprador no Hotmart,
I want que minha conta seja criada automaticamente ao comprar e revogada ao cancelar,
So that eu tenha acesso imediato apos pagamento e perca acesso ao cancelar.

**Acceptance Criteria:**

**Given** webhook de compra recebido do Hotmart em `POST /api/v1/webhooks/hotmart`
**When** a assinatura HMAC e valida
**Then** usuario e criado no Firebase Auth com email e senha temporaria
**And** custom claims sao setados: `{role: "trader", subscription: "active"}`
**And** documento e criado em `users/{userId}` no Firestore com dados do perfil
**And** documento e criado em `users/{userId}/subscriptions/{subId}` com dados da assinatura Hotmart
**And** email com credenciais e enviado ao usuario

**Given** webhook de cancelamento ou vencimento recebido do Hotmart
**When** a assinatura HMAC e valida
**Then** custom claims sao atualizados: `{subscription: "cancelled"}`
**And** documento de subscription e atualizado com status e data

**Given** webhook com assinatura HMAC invalida
**When** o endpoint recebe o request
**Then** retorna 401 e nao processa o webhook

**Given** webhook duplicado (mesmo request_id)
**When** o endpoint recebe o request
**Then** o processamento e idempotente (nao cria usuario duplicado)

### Story 1.5: Onboarding - Termos de Uso e Disclaimer

As a novo usuario,
I want aceitar os termos de uso e disclaimer de risco antes de acessar a plataforma,
So that eu esteja ciente dos riscos e a plataforma tenha conformidade legal.

**Acceptance Criteria:**

**Given** um usuario autenticado que ainda nao aceitou os termos
**When** o usuario tenta acessar qualquer rota protegida
**Then** e redirecionado para `/onboarding/terms`
**And** a pagina exibe termos de uso completos e disclaimer de risco financeiro
**And** checkbox de aceite obrigatorio esta presente
**And** botao de confirmar so fica ativo apos marcar o checkbox
**And** ao confirmar, `termsAccepted: true` e `termsAcceptedAt: timestamp` sao salvos no documento do usuario via API REST
**And** consentimento LGPD e registrado junto com o aceite dos termos
**And** usuario e redirecionado para o proximo passo do onboarding (assessment ou dashboard)

**Given** um usuario que ja aceitou os termos
**When** o usuario acessa a plataforma
**Then** nao e redirecionado para a pagina de termos

### Story 1.6: Assessment de Nivel e Configuracao do Ambiente

As a novo trader,
I want completar um assessment que classifique meu nivel,
So that a plataforma se adapte ao meu conhecimento e experiencia.

**Acceptance Criteria:**

**Given** um usuario que aceitou os termos mas nao completou o assessment
**When** o usuario acessa a plataforma
**Then** e redirecionado para `/onboarding/assessment`
**And** questionario com perguntas sobre experiencia de trading e conhecimento financeiro e exibido
**And** ao finalizar, o sistema classifica o trader como iniciante, intermediario ou avancado
**And** resultado e salvo no perfil: `traderLevel`, `assessmentCompleted: true`, `assessmentCompletedAt: timestamp`
**And** ambiente e configurado automaticamente: conteudo educacional filtrado por nivel, missoes adequadas ao nivel
**And** usuario e redirecionado para o dashboard principal

**Given** um usuario que ja completou o assessment
**When** o usuario acessa a plataforma
**Then** nao e redirecionado para o assessment
**And** o nivel pode ser visualizado no perfil

---

## Epic 2: Dashboard do Trader & Performance

Traders podem visualizar o desempenho da carteira com comparativo vs CDI, historico de operacoes e status de atualizacao de dados.

### Story 2.1: Dashboard Principal - Carteira vs CDI

As a trader,
I want visualizar meu dashboard com comparativo de performance da carteira vs CDI,
So that eu acompanhe se meus investimentos estao superando o benchmark.

**Acceptance Criteria:**

**Given** um trader autenticado com dados de operacoes disponiveis
**When** o trader acessa `/dashboard`
**Then** secao de performance e exibida acima do ecossistema de IAs na tela principal (posicionamento definido: secao integrada ao dashboard, nao pagina separada — alinhado com principio UX "resultado visivel primeiro")
**And** grafico de linha exibe evolucao da carteira vs CDI no periodo selecionado
**And** cards de resumo mostram: rentabilidade total, rentabilidade vs CDI (multiplicador), saldo atual
**And** filtros de periodo estao disponiveis (7d, 30d, 90d, YTD, todos)
**And** dados sao carregados via Firebase onSnapshot para atualizacao real-time
**And** skeleton loading e exibido durante carregamento (nunca tela em branco)
**And** dashboard carrega em < 3s (NFR3)

**Given** um trader sem dados de operacoes
**When** o trader acessa o dashboard
**Then** estado vazio e exibido com mensagem orientativa
**And** dashboard permanece funcional

### Story 2.2: Historico de Operacoes e Resultados

As a trader,
I want visualizar o historico completo das minhas operacoes e resultados,
So that eu acompanhe cada trade realizado e seus resultados.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa a secao de historico no dashboard
**Then** tabela exibe lista de operacoes com: data, ativo, mercado, entrada, saida, volume, P&L
**And** ordenacao por data (mais recente primeiro) e padrao
**And** filtros por mercado (B3, indice, cripto), periodo e ativo estao disponiveis
**And** paginacao implementada (20 itens por pagina)
**And** dados individuais sao isolados — trader ve apenas seus proprios dados (NFR15)
**And** valores monetarios formatados em BRL (R$) com centavos
**And** P&L positivo em verde, negativo em vermelho

**Given** um trader sem operacoes
**When** o trader acessa o historico
**Then** estado vazio com mensagem informativa e exibido

### Story 2.3: Acertividade dos Agentes e Status de Atualizacao

As a trader,
I want ver a taxa de acertividade das recomendacoes e o status de atualizacao dos dados,
So that eu saiba a qualidade das recomendacoes e quando os dados foram atualizados.

**Acceptance Criteria:**

**Given** um trader autenticado no dashboard
**When** dados de recomendacoes dos agentes estao disponiveis
**Then** card exibe taxa de acertividade (% de recomendacoes com resultado positivo)
**And** tooltip explica como a acertividade e calculada

**Given** dados de operacoes atualizados pelo operador
**When** o trader visualiza o dashboard
**Then** indicador mostra data/hora da ultima atualizacao de dados
**And** se dados tem mais de 24h sem atualizacao, indicador muda para amarelo com aviso
**And** status e visivel em todas as paginas relevantes do trader

**Given** nenhum dado de recomendacao disponivel (agentes ainda nao operacionais)
**When** o trader visualiza o card de acertividade
**Then** mensagem "Disponivel quando agentes estiverem operacionais" e exibida

---

## Epic 3: Educacao Integrada

Traders podem assistir aulas ao vivo via Zoom, videos gravados via Panda Video, visualizar a grade semanal e fazer download de materiais. Admins gerenciam todo o conteudo educacional.

### Story 3.1: Grade Semanal e Aulas ao Vivo via Zoom

As a trader,
I want visualizar a grade da semana com aulas ao vivo e acessar via Zoom,
So that eu participe das aulas ao vivo e organize minha agenda de aprendizado.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/education/live`
**Then** grade da semana exibe todas as aulas programadas com: titulo, professor, categoria, horario, duracao
**And** aulas sao organizadas por dia da semana em formato de calendario/timeline
**And** aulas filtradas pelo nivel do trader (iniciante/intermediario/avancado)
**And** cada aula exibe botao para acessar a sala Zoom (link/embed)
**And** aulas passadas sao visualmente diferenciadas das futuras
**And** colecao `education_live_classes` no Firestore armazena os dados

**Given** uma aula ao vivo em andamento
**When** o trader clica no botao de acesso
**Then** Zoom abre em nova aba ou embed na pagina

**Given** nenhuma aula programada para a semana
**When** o trader acessa a grade
**Then** mensagem "Nenhuma aula programada para esta semana" e exibida

### Story 3.2: Videos Gravados via Panda Video

As a trader,
I want assistir videos educacionais gravados organizados por assunto e categoria,
So that eu aprenda no meu ritmo com conteudo sob demanda.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/education/videos`
**Then** lista de videos gravados e exibida, organizados por categorias e assuntos
**And** videos filtrados pelo nivel do trader
**And** cada card de video exibe: titulo, descricao, categoria, thumbnail
**And** ao clicar, player Panda Video e exibido via embed (iframe/SDK)
**And** backend consulta Panda Video API para listagem de videos
**And** colecao `education_videos` no Firestore armazena metadados (pandaVideoId, categoria, nivel)

**Given** Panda Video API indisponivel
**When** o trader acessa a pagina de videos
**Then** mensagem de fallback "Videos temporariamente indisponiveis" e exibida
**And** resto da plataforma continua funcional (degradacao graciosa)

### Story 3.3: Biblioteca de Materiais

As a trader,
I want fazer download de materiais educacionais (PDFs, planilhas),
So that eu tenha acesso a conteudo complementar para estudo offline.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/education/library`
**Then** lista de materiais e exibida com: titulo, descricao, categoria, tipo de arquivo, tamanho
**And** materiais filtrados pelo nivel do trader
**And** botao de download gera signed URL do Firebase Storage
**And** PDFs podem ser visualizados inline (preview) antes de download
**And** colecao `education_materials` no Firestore armazena metadados (fileUrl, fileType, fileSize)

**Given** um material indisponivel no Storage
**When** o trader tenta download
**Then** mensagem de erro amigavel e exibida

### Story 3.4: Admin CRUD Educacao

As a admin,
I want cadastrar, editar e remover aulas ao vivo, videos e materiais da biblioteca,
So that eu gerencie todo o conteudo educacional da plataforma.

**Acceptance Criteria:**

**Given** um admin autenticado em `/admin/education`
**When** o admin gerencia aulas ao vivo
**Then** CRUD completo de aulas: titulo, professor, categoria, link Zoom, horario, duracao, nivel do trader
**And** dados salvos na colecao `education_live_classes`

**Given** um admin gerenciando videos
**When** o admin cadastra ou edita video
**Then** formulario aceita: titulo, descricao, categoria, assunto, nivel, pandaVideoId
**And** backend valida existencia do video na Panda Video API
**And** metadados salvos na colecao `education_videos`

**Given** um admin gerenciando biblioteca
**When** o admin faz upload de material
**Then** arquivo (PDF ou planilha) e enviado ao Firebase Storage via backend (`file_service`)
**And** metadados salvos na colecao `education_materials` com fileUrl, fileType, fileSize
**And** admin pode editar metadados e remover materiais

**Given** um admin configurando conteudo por nivel
**When** o admin define nivel para qualquer conteudo educacional
**Then** campo `traderLevel` e salvo no documento
**And** traders so veem conteudo do seu nivel ou inferior

---

## Epic 4: Gamificacao

Traders acumulam XP, progridem em ranks, mantem streaks, completam missoes diarias e desafios semanais, e competem no leaderboard semanal.

### Story 4.1: Engine de XP e Sistema de Ranks

As a trader,
I want acumular XP ao realizar acoes na plataforma e progredir em ranks,
So that eu tenha uma experiencia gamificada que me motive a usar a plataforma.

**Acceptance Criteria:**

**Given** um trader autenticado realizando acoes na plataforma
**When** o trader completa uma acao que gera XP (assistir aula, explorar agente, acessar dashboard)
**Then** evento e registrado em `users/{userId}/xp_events` com: source, action, xpAmount, timestamp
**And** XP total do usuario e atualizado no documento `users/{userId}` campo `xp`
**And** gamification_service expoe funcao `award_xp(userId, source, action, xpAmount)` chamada pelo service que gerou a acao (sincrono no MVP)
**And** engine de XP e generica e event-driven — aceita qualquer source/action. Eventos especificos (ex: `education.video_watched`, `education.class_attended`, `agent.registry_explored`) serao registrados pelos respectivos modulos (Epic 3, Epic 5) quando implementados
**And** para testes isolados desta story, XP pode ser concedido via acao generica `platform.daily_login` (acesso diario)

**Given** um trader com XP suficiente para progredir
**When** o XP acumulado atinge o threshold do proximo rank
**Then** rank e atualizado automaticamente no perfil (Trader -> Analista -> niveis superiores)
**And** notificacao visual de rank up e exibida

**Given** um trader visualizando seu perfil
**When** o trader acessa a sidebar de gamificacao
**Then** barra de progressao de XP exibe: XP atual, XP necessario para proximo rank, rank atual
**And** dados carregam via Firebase onSnapshot (real-time)

### Story 4.2: Streaks e Missoes Diarias

As a trader,
I want manter meu streak de dias consecutivos e completar missoes diarias,
So that eu mantenha o habito de acessar a plataforma e ganhe recompensas.

**Acceptance Criteria:**

**Given** um trader acessando a plataforma em dias consecutivos
**When** o trader faz login em um novo dia
**Then** streak e incrementado no campo `streak` do documento do usuario
**And** indicador visual de streak e atualizado na sidebar de gamificacao
**And** streak exibe icone de fogo com contador de dias

**Given** um trader que perdeu um dia de acesso
**When** o trader faz login apos 1+ dia sem acesso
**Then** streak e resetado para 1
**And** indicador visual reflete o reset

**Given** missoes diarias configuradas pelo admin
**When** o trader acessa a lista de missoes
**Then** missoes do dia sao exibidas com: titulo, descricao, recompensa XP, status (completa/pendente)
**And** missoes sao carregadas da colecao `gamification_missions` (type: daily, isActive: true)
**And** ao completar criterio da missao, progresso e registrado em `users/{userId}/gamification_progress`
**And** XP e concedido automaticamente ao completar missao

### Story 4.3: Desafios Semanais e Leaderboard

As a trader,
I want completar desafios semanais e ver minha posicao no ranking,
So that eu compita com outros traders e ganhe recompensas maiores.

**Acceptance Criteria:**

**Given** desafios semanais configurados pelo admin
**When** o trader acessa a secao de desafios
**Then** desafios da semana sao exibidos com: titulo, descricao, recompensa XP, progresso, prazo
**And** desafios carregados da colecao `gamification_missions` (type: weekly, isActive: true)
**And** progresso e rastreado em `users/{userId}/gamification_progress`
**And** XP concedido ao completar desafio

**Given** um trader querendo ver o ranking
**When** o trader acessa o leaderboard
**Then** ranking semanal exibe Top 50 usuarios com: posicao, nome, XP da semana, rank
**And** posicao do trader e destacada na lista
**And** dados carregados da colecao `leaderboard/{period}`
**And** leaderboard atualizado periodicamente (recalculo via backend)

### Story 4.4: Admin Config Gamificacao

As a admin,
I want configurar missoes diarias, desafios semanais e regras de XP,
So that eu controle a experiencia de gamificacao da plataforma.

**Acceptance Criteria:**

**Given** um admin autenticado em `/admin/gamification`
**When** o admin gerencia missoes
**Then** CRUD completo de missoes: titulo, descricao, xpReward, type (daily/weekly), criteria, isActive
**And** dados salvos na colecao `gamification_missions`
**And** admin pode ativar/desativar missoes individualmente

**Given** um admin configurando regras de XP
**When** o admin define recompensas por acao
**Then** mapeamento acao -> XP e configuravel (ex: assistir video = 10 XP, completar missao = 50 XP)
**And** thresholds de rank sao configuraveis (ex: 0-100 XP = Trader, 101-500 = Analista)

### Story 4.5: Sidebar de Gamificacao e Barra de Progressao

As a trader,
I want ver minha progressao de XP, rank, streak e missoes em uma sidebar persistente,
So that eu acompanhe meu progresso em qualquer pagina da plataforma.

**Acceptance Criteria:**

**Given** um trader autenticado em qualquer pagina
**When** a pagina carrega
**Then** sidebar de gamificacao exibe: rank atual, barra de XP com progressao, streak com icone, missoes do dia com status
**And** dados carregam via Firebase onSnapshot (atualizacao real-time)
**And** sidebar e responsiva (colapsavel em telas menores)
**And** componentes: GamificationSidebar, XpBar, StreakTracker, DailyMissions
**And** FR23 atendido: evolucao de nivel/rank com barra de progressao e XP visivel

---

## Epic 5: Registry de Agentes, Runtime Abstraction & Experiencias de Interacao

Traders exploram o ecossistema de agentes de IA e interagem com agentes conversacionais ou action. Admins cadastram agentes com metadata de runtime no registry. Backend normaliza a execucao via runtimes externos. Auditoria, feedback e observabilidade permanecem consistentes.

### Story 5.1: Registry de Agentes - Workspace Trader

As a trader,
I want explorar o ecossistema de agentes e abrir um workspace do agente selecionado,
So that eu interaja com cada agente no formato adequado.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/agents`
**Then** lista de agentes e exibida com: nome, descricao, tipo, mercados suportados, status (ativo/inativo) e identidade visual
**And** agentes inativos sao visualmente diferenciados
**And** dados carregados da colecao `agent_configs` via API REST

**Given** um trader selecionando um agente
**When** o workspace do agente e carregado
**Then** a experiencia principal respeita `interaction_mode`
**And** agentes `conversation` carregam historico do usuario, se houver, ou criam nova sessao sob demanda
**And** agentes `action` exibem formulario e painel de resultado sem exigir sessao
**And** componentes: AgentCard, AgentWorkspace, ConversationalAgentView, ActionAgentView

### Story 5.2: Admin CRUD Registry de Agentes com Metadata de Runtime

As a admin,
I want cadastrar, editar, ativar/desativar e remover agentes de IA no registry com metadata de runtime,
So that eu gerencie corretamente a experiencia entregue aos traders.

**Acceptance Criteria:**

**Given** um admin autenticado em `/admin/agents`
**When** o admin cadastra um novo agente
**Then** formulario aceita: nome, descricao, tipo, mercados[], status, runtimeEndpoint, interactionMode, transportMode, resultMode, rendererKey, supportsSession, inputSchema e config{}
**And** documento e criado na colecao `agent_configs/{agentId}`
**And** campos createdAt, updatedAt e createdBy sao preenchidos automaticamente

**Given** um admin editando um agente existente
**When** o admin salva as alteracoes
**Then** documento e atualizado no Firestore com updatedAt atualizado
**And** validacoes impedem combinacoes invalidas entre `interactionMode`, `transportMode`, `resultMode` e `supportsSession`

**Given** um admin ativando/desativando um agente
**When** o admin altera o status
**Then** campo `status` e atualizado (active/inactive)
**And** alteracao reflete imediatamente na visualizacao do trader

**Given** um admin removendo um agente
**When** o admin confirma a remocao
**Then** documento e removido da colecao `agent_configs`

### Story 5.3: Agent Runtime Provider via Cloud Run

As a plataforma,
I want ter uma camada de execucao de agentes baseada em provider interno,
So that runtimes externos em Cloud Run sejam consumidos sem acoplamento no frontend.

**Acceptance Criteria:**

**Given** a camada de execucao implementada em `agent_service.py`
**When** um agente e executado
**Then** `agent_service` seleciona o provider apropriado com base no metadata do agente
**And** `CloudRunAgentProvider` realiza a chamada ao runtime configurado
**And** timeout configuravel por agente, retry com backoff exponencial e circuit breaker sao aplicados
**And** logs de cada chamada sao registrados (request_id, agent_id, status, duration)

**Given** um runtime de agente indisponivel
**When** a plataforma tenta se comunicar
**Then** resposta 503 e retornada ao frontend com mensagem orientativa
**And** fallback UI e exibido no frontend (degradacao graciosa - NFR22)
**And** outros agentes continuam funcionando normalmente

**Given** respostas heterogeneas dos runtimes externos
**When** o backend recebe o retorno
**Then** a resposta e normalizada em um envelope canonico unico para agentes `conversation` e `action`

### Story 5.4: Audit Logs e Sistema de Feedback Normalizados

As a plataforma,
I want registrar execucoes dos agentes em logs imutaveis e coletar feedback dos traders,
So that haja auditoria completa e melhoria continua independentemente do modo do agente.

**Acceptance Criteria:**

**Given** uma execucao de agente processada
**When** o resultado e gerado
**Then** log e criado na colecao `audit_logs/{logId}` com: userId, agentId, interactionMode, resultMode, inputData, normalizedResult, timestamp, requestId
**And** documento e append-only (NUNCA update ou delete)
**And** apenas backend (Admin SDK) escreve na colecao
**And** `audit_service` e chamado por qualquer service que gere outputs dos agentes

**Given** um trader visualizando um output recomendacional
**When** o trader submete feedback
**Then** feedback (rating, comentario) e salvo na colecao `recommendations/{recId}` campo `feedback`
**And** API REST `POST /api/v1/agents/{id}/feedback` processa o feedback
**And** o fluxo suporta agentes `conversation` e `action`

### Story 5.5: Dual Interaction Modes para Paginas de Agentes

As a trader,
I want interagir com agentes conversacionais ou action na mesma plataforma,
So that cada agente use o fluxo mais eficiente para seu tipo de trabalho.

**Acceptance Criteria:**

**Given** um trader autenticado na pagina de um agente
**When** o agente possui `interaction_mode=conversation`
**Then** a UI renderiza experiencia conversacional com input livre e historico
**And** stream e aberto apenas quando `transport_mode=stream`
**And** indicador de progresso visual e exibido durante processamento (NFR7)

**Given** um trader autenticado na pagina de um agente
**When** o agente possui `interaction_mode=action`
**Then** a UI renderiza formulario guiado por `input_schema`
**And** a execucao acontece via request/response quando `transport_mode=request_response`
**And** o resultado e exibido como `markdown` ou `structured_json` conforme metadata

**Given** um agente streaming com desconexao temporaria
**When** o frontend detecta queda de conexao
**Then** reconexao automatica com backoff e tentada
**And** estado da UI reflete a desconexao temporaria
**And** componentes: AgentWorkspace, ConversationalAgentView, ActionAgentView, useAgentStream

### Story 5.6: Observabilidade e Visualizacao de Audit Logs

As a admin da plataforma,
I want visualizar audit logs dos agentes em uma interface administrativa com filtros e paginacao,
So that eu consiga monitorar execucoes, diagnosticar falhas e auditar o comportamento dos agentes sem depender do console Firebase.

**Acceptance Criteria:**

**Given** um admin autenticado
**When** acessa endpoint de logs administrativos
**Then** API `GET /api/v1/admin/audit-logs` retorna logs de `audit_logs` com wrapper `{data, meta}`
**And** suporta filtros por `agent_id`, `user_id`, `request_id`, `action`, `date_from`, `date_to`
**And** suporta paginacao

**Given** um admin autenticado no frontend
**When** acessa `/admin/audit-logs`
**Then** lista de logs e exibida em tabela com filtros, loading, estado vazio e erro tratados

**Given** payloads extensos ou sensiveis nos logs
**When** admin visualiza detalhes
**Then** dados sao apresentados de forma truncada ou sanitizada
**And** nao ha exposicao de campos sensiveis proibidos

### Story 5.7: Renderer Registry para Resultados Estruturados

As a trader,
I want visualizar resultados estruturados dos agentes de forma clara,
So that eu entenda o output sem precisar interpretar JSON bruto.

**Acceptance Criteria:**

**Given** uma resposta com `resultMode=structured_json`
**When** o frontend recebe `rendererKey` suportado
**Then** o resultado e exibido com componente registrado especifico

**Given** uma resposta com `rendererKey` desconhecido
**When** o frontend nao encontra renderer especializado
**Then** fallback `JsonFallbackCard` e exibido sem quebrar a experiencia

**Given** multiplos agentes compartilham o mesmo tipo de output
**When** usam o mesmo `rendererKey`
**Then** a interface permanece consistente e reutilizavel

---

## Epic 6: Input de Dados Operacionais

Operador insere resultados das operacoes do bot Nelogica via formulario dedicado com validacao. Dados alimentam automaticamente os dashboards de todos os traders.

### Story 6.1: Formulario de Input Nelogica

As a operador,
I want inserir resultados das operacoes do bot Nelogica via formulario dedicado,
So that os dados alimentem os dashboards de todos os traders.

**Acceptance Criteria:**

**Given** um operador autenticado (role: operador) em `/panel`
**When** o operador acessa o painel
**Then** formulario de input e exibido com campos: ativo, mercado, preco entrada, preco saida, volume, P&L, timestamp da operacao
**And** campos obrigatorios sao marcados
**And** formulario usa React Hook Form + Zod para validacao client-side
**And** componente OperatorPanel e utilizado

**Given** o operador preenchendo o formulario
**When** o operador submete os dados
**Then** backend valida: valores numericos, ativo existente, timestamp valido, mercado valido (B3/indice/cripto)
**And** dados sao salvos na colecao `operations/{operationId}` com operatorId e createdAt
**And** confirmacao visual de sucesso e exibida
**And** API REST `POST /api/v1/operator/operations` processa o input

**Given** dados invalidos submetidos
**When** a validacao falha
**Then** mensagens de erro especificas por campo sao exibidas
**And** formulario mantem dados preenchidos para correcao

### Story 6.2: Validacao, Processamento Batch e Integracao com Dashboards

As a operador,
I want inserir multiplas operacoes e ter certeza que os dados estao corretos e integrados nos dashboards,
So that os traders vejam dados precisos e atualizados.

**Acceptance Criteria:**

**Given** operacoes inseridas pelo operador
**When** os dados sao salvos no Firestore na colecao `operations/{operationId}`
**Then** dados sao gravados com campos: userId (trader associado), operatorId, ativo, mercado, entrada, saida, volume, pnl, timestamp, createdAt
**And** cada operacao e associada ao trader correto via campo userId
**And** security rules garantem que trader so le operacoes com seu userId (isolamento NFR15)
**And** dados ficam automaticamente disponiveis para consumo por qualquer modulo via Firebase onSnapshot (dashboards do Epic 2 consomem quando implementados)

**Given** o operador precisando inserir multiplas operacoes
**When** o operador usa o modo batch
**Then** formulario suporta adicionar multiplas operacoes em sequencia
**And** lista de operacoes pendentes e exibida antes de submissao final
**And** operador pode revisar e editar antes de confirmar batch
**And** API REST `POST /api/v1/operator/operations/batch` processa multiplas operacoes

**Given** operacoes inseridas
**When** o operador visualiza historico
**Then** lista de operacoes inseridas e exibida com: data, ativo, valores, status
**And** operador pode filtrar por data e mercado
**And** dados ficam estruturados para consumo futuro pelos agentes (Phase 2)

---

## Epic 7: Painel Administrativo & Metricas

Admins gerenciam catalogo de cursos/produtos, visualizam metricas de negocio, recebem alertas criticos e gerenciam usuarios.

### Story 7.1: Dashboard de Metricas de Negocio

As a admin,
I want visualizar metricas de negocio em tempo real,
So that eu acompanhe a saude da plataforma e tome decisoes baseadas em dados.

**Acceptance Criteria:**

**Given** um admin autenticado em `/admin/dashboard`
**When** o admin acessa o dashboard
**Then** metricas sao exibidas: MRR, churn mensal, total de assinantes ativos, DAU/MAU, engajamento
**And** graficos de evolucao temporal para cada metrica principal
**And** dados calculados a partir de colecoes Firestore (users, subscriptions, xp_events)
**And** dashboard carrega em < 3s
**And** skeleton loading durante carregamento

**Given** dados de metricas disponiveis
**When** o admin filtra por periodo
**Then** metricas sao recalculadas para o periodo selecionado
**And** comparativo com periodo anterior e exibido (ex: churn este mes vs mes passado)

### Story 7.2: Gestao de Usuarios e Catalogo

As a admin,
I want gerenciar usuarios da plataforma e o catalogo de cursos/produtos,
So that eu tenha controle completo sobre a base de usuarios e ofertas.

**Acceptance Criteria:**

**Given** um admin em `/admin/users`
**When** o admin acessa a gestao de usuarios
**Then** lista paginada de usuarios com: nome, email, role, nivel, status da subscription, data de cadastro
**And** busca por nome ou email
**And** filtros por role, nivel e status
**And** admin pode visualizar detalhes completos do usuario
**And** admin pode alterar role do usuario (via Firebase Auth custom claims pelo backend)
**And** admin pode desativar/reativar usuario

**Given** um admin em `/admin/education` (secao catalogo)
**When** o admin gerencia cursos e produtos
**Then** CRUD de cursos/produtos com: titulo, descricao, categoria, nivel, status (ativo/inativo)
**And** associacao de conteudo educacional (videos, aulas, materiais) a cursos

### Story 7.3: Alertas de Metricas Criticas

As a admin,
I want receber alertas quando metricas atingem limites criticos,
So that eu possa agir rapidamente antes que problemas escalonem.

**Acceptance Criteria:**

**Given** metricas configuradas com limites criticos
**When** churn mensal ultrapassa 5%
**Then** alerta visual e exibido no dashboard admin com destaque vermelho
**And** detalhes do alerta incluem: metrica, valor atual, limite, tendencia

**Given** outras metricas com limites
**When** DAU/MAU cai abaixo de 40% ou MRR cai abaixo do target
**Then** alertas correspondentes sao exibidos

**Given** um admin visualizando alertas
**When** o admin acessa a secao de alertas
**Then** historico de alertas disparados e exibido com timestamps
**And** admin pode marcar alertas como "tratados"
**And** limites de alerta sao configuraveis pelo admin

---

## Epic 8: Suporte, LGPD & Compliance

Traders acessam chat de suporte embeddado. Suporte visualiza historico do trader. Conformidade LGPD com consentimento, exclusao e portabilidade.

### Story 8.1: Chat de Suporte Embeddado

As a trader,
I want acessar um chat de suporte direto na plataforma,
So that eu resolva duvidas e problemas sem sair da plataforma.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/support` ou clica no widget de suporte
**Then** widget de chat de terceiro e carregado e exibido
**And** dados do usuario (nome, email, role, nivel) sao passados ao widget para contexto
**And** widget nao interfere com outras funcionalidades da plataforma
**And** widget e responsivo e funciona em desktop e tablet

**Given** o servico de chat indisponivel
**When** o widget nao carrega
**Then** fallback com informacoes de contato alternativo e exibido (email, FAQ)
**And** degradacao graciosa — resto da plataforma nao e afetado

### Story 8.2: Acesso ao Historico do Trader (Suporte)

As a atendente de suporte,
I want acessar o historico de operacoes e recomendacoes de um trader,
So that eu possa entender o contexto e resolver problemas rapidamente.

**Acceptance Criteria:**

**Given** um usuario com role suporte autenticado
**When** o atendente busca um trader por email ou nome
**Then** perfil do trader e exibido com: dados pessoais, nivel, rank, XP, subscription status
**And** historico de operacoes do trader e acessivel (somente leitura)
**And** historico de recomendacoes e feedback dos agentes e acessivel (colecao `audit_logs` e `recommendations`)
**And** API REST `GET /api/v1/support/users/{id}/history` retorna dados
**And** atendente NAO pode alterar dados do trader (somente leitura)

**Given** busca sem resultados
**When** o atendente pesquisa um email inexistente
**Then** mensagem "Usuario nao encontrado" e exibida

### Story 8.3: LGPD - Consentimento, Exclusao e Portabilidade

As a trader,
I want ter controle sobre meus dados pessoais conforme a LGPD,
So that meus direitos de privacidade sejam respeitados.

**Acceptance Criteria:**

**Given** um trader autenticado em `/profile`
**When** o trader acessa a secao de privacidade
**Then** status do consentimento LGPD e exibido com data de aceite
**And** opcao de revogar consentimento esta disponivel

**Given** um trader solicitando exclusao de dados
**When** o trader acessa "Solicitar exclusao dos meus dados"
**Then** confirmacao com aviso de consequencias e exibida
**And** ao confirmar, API REST `POST /api/v1/users/me/data-deletion` processa a solicitacao
**And** soft-delete e aplicado: dados marcados para exclusao com periodo de retencao conforme politica
**And** apos periodo de retencao, dados sao permanentemente removidos
**And** conta no Firebase Auth e desativada
**And** log de auditoria registra a solicitacao

**Given** um trader solicitando portabilidade
**When** o trader acessa "Exportar meus dados"
**Then** API REST `GET /api/v1/users/me/data-export` gera arquivo com todos os dados pessoais
**And** arquivo inclui: perfil, historico de operacoes, recomendacoes, feedback, XP, missoes completadas
**And** formato JSON ou CSV para download
**And** log de auditoria registra a solicitacao de exportacao
