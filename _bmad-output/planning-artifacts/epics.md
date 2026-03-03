---
stepsCompleted: [step-01-validate-prerequisites, step-02-design-epics, step-03-create-stories, step-04-final-validation]
status: complete
completedAt: '2026-03-03'
inputDocuments: [prd.md, architecture.md, ux-design-specification.md]
---

# ai-finance-app - Epic Breakdown

## Overview

This document provides the complete epic and story breakdown for ai-finance-app, decomposing the requirements from the PRD, UX Design if it exists, and Architecture requirements into implementable stories.

## Requirements Inventory

### Functional Requirements

**Onboarding & Autenticação:**
- FR1: Conta criada automaticamente via webhook de compra do Hotmart
- FR2: Acesso com credenciais recebidas por email
- FR3: Acesso revogado automaticamente via webhook cancelamento/vencimento
- FR4: Aceite obrigatório de termos de uso e disclaimer de risco antes do primeiro acesso
- FR5: Assessment inicial classifica nível (iniciante/intermediário/avançado)
- FR6: Ambiente configurado automaticamente baseado no assessment

**Agentes de IA:**
- FR7: Plataforma exibe ecossistema de agentes de IA cadastrados, com status (ativo/inativo), descrição e ação principal
- FR8: Análise técnica automatizada de ativos via agente especializado
- FR9: Leitura inteligente de fluxo de ordens e volume via agente especializado
- FR10: Análise de padrões históricos e probabilidades via agente especializado
- FR11: Recomendações otimizadas de entrada e saída via agente de execução
- FR12: Risco ajustado dinamicamente via agente de gestão de risco adaptativa
- FR13: Cada agente opera de forma especializada por tipo de operação e mercado (B3, índice, cripto)
- FR14: Logs de todas as recomendações com timestamp, input data, decisão, justificativa e resultado
- FR15: Feedback do trader sobre qualidade das recomendações

**Modos de Operação:**
- FR16: Modo autônomo — IA executa, trader observa
- FR17: Modo guiado — IA recomenda ação específica com explicação, trader executa
- FR18: Alternância entre modo autônomo e guiado
- FR19: Recomendações do modo guiado incluem probabilidade histórica de acerto

**Aprendizado Individual Adaptativo:**
- FR20: Sistema aprende com histórico individual de operações de cada trader
- FR21: Identificação de padrões de erro recorrentes por trader
- FR22: Ajuste personalizado de estratégias de risco baseado em comportamento individual
- FR23: Evolução progressiva das recomendações ao longo do tempo

**Dashboard & Performance:**
- FR24: Dashboard com comparativo de carteira vs CDI
- FR25: Taxa de acertividade das recomendações dos agentes
- FR26: Histórico de operações e resultados
- FR27: Evolução de nível/rank do trader com barra de progressão e XP
- FR28: Dados em tempo real via WebSocket nas páginas de interação com agentes

**Educação Integrada:**
- FR29: Trader acessa aulas ao vivo com botão "Entrar na Sala" durante horário programado
- FR30: Trader acessa gravações de aulas anteriores
- FR31: Trader visualiza grade da semana com todas as aulas programadas (categoria, professor, horário, duração)
- FR32: Trader acessa biblioteca de materiais (PDFs, planilhas Excel) para download
- FR33: Admin configura conteúdo educacional por nível do trader (iniciante/intermediário/avançado)
- FR34: Admin cadastra, edita e remove aulas ao vivo (título, professor, categoria, horário, duração)
- FR35: Admin faz upload e gerencia materiais da biblioteca (PDFs, planilhas)

**Gamificação:**
- FR36: Trader acumula XP ao completar ações na plataforma (usar IAs, assistir aulas, analisar gráficos)
- FR37: Trader progride em ranks (Trader → Analista → níveis superiores) baseado em XP acumulado
- FR38: Trader mantém streak de dias consecutivos de acesso com indicador visual
- FR39: Trader recebe missões diárias com recompensas de XP
- FR40: Trader recebe desafios semanais com recompensas maiores de XP
- FR41: Trader visualiza ranking semanal (leaderboard) com posição entre os Top 50 usuários
- FR42: Admin configura missões diárias, desafios semanais e regras de XP

**Input de Dados Operacionais:**
- FR43: Operador insere resultados do bot Nelogica via formulário dedicado
- FR44: Validação de dados inseridos (valores, ativos, timestamps)
- FR45: Dados integrados nos dashboards de todos os traders
- FR46: Dados alimentam aprendizado dos agentes

**Painel Administrativo:**
- FR47: Admin cadastra, edita, ativa/desativa e remove agentes de IA na plataforma (nome, descrição, tipo, configurações)
- FR48: Admin gerencia catálogo de cursos e produtos
- FR49: Dashboard de métricas (MRR, churn, assinantes, engajamento, DAU/MAU)
- FR50: Alertas quando métricas atingem limites críticos
- FR51: Visualização e gestão de usuários

**Suporte & Acesso:**
- FR52: Chat de suporte embeddado
- FR53: Suporte acessa histórico de operações e recomendações do trader
- FR54: Status de atualização de dados visível ao trader
- FR55: RBAC com 4 roles (trader, operador, admin, suporte)
- FR56: Consentimento explícito para coleta de dados (LGPD)
- FR57: Direito de exclusão de dados pessoais (LGPD)
- FR58: Portabilidade de dados (LGPD)
- FR59: Criptografia de dados financeiros em trânsito e em repouso

### NonFunctional Requirements

**Performance:**
- NFR1: First Contentful Paint < 2s
- NFR2: Time to Interactive < 4s
- NFR3: Carregamento dashboard < 3s
- NFR4: WebSocket latência < 500ms
- NFR5: API responses (CRUD, auth) < 1s
- NFR6: Lighthouse score > 70
- NFR7: Páginas de agentes com indicador de progresso obrigatório (latência variável)

**Segurança:**
- NFR8: TLS 1.3 em trânsito, AES-256 em repouso para dados financeiros
- NFR9: JWT com expiração + refresh token seguro
- NFR10: RBAC com 4 roles e permissões estritamente segregadas
- NFR11: Logs imutáveis de recomendações dos agentes e ações administrativas
- NFR12: LGPD — consentimento, exclusão, portabilidade, política de retenção
- NFR13: Validação de assinatura de webhooks Hotmart
- NFR14: Rate limiting, CSRF, XSS prevention, SQL injection prevention
- NFR15: Dados financeiros individuais nunca expostos a outros usuários

**Escalabilidade:**
- NFR16: 10.000 usuários simultâneos (pico abertura mercado 10h)
- NFR17: Arquitetura suporta 10x sem redesign
- NFR18: Milhares de conexões WebSocket simultâneas
- NFR19: Google Agent Engine gerencia escalabilidade dos agentes
- NFR20: Banco de dados projetado para crescimento de dados de operações

**Confiabilidade:**
- NFR21: Uptime 99.9% (~8.7h downtime/ano)
- NFR22: Zero data loss — replicação e backup obrigatórios
- NFR23: Failover automático, health checks
- NFR24: Backup contínuo/incremental com point-in-time recovery
- NFR25: Degradação graciosa — agente indisponível não afeta os demais
- NFR26: Alertas automáticos para degradação, erros e indisponibilidade

**Acessibilidade & Responsividade:**
- NFR27: WCAG 2.1 nível A (contraste, navegação por teclado, labels, alt text)
- NFR28: Desktop como experiência primária
- NFR29: Tablet funcional com layout adaptado
- NFR30: Mobile browser desejável — experiência simplificada

**Arquitetura Web:**
- NFR31: SPA com navegação sem reload
- NFR32: Real-time via WebSocket/SSE nas páginas de agentes
- NFR33: Chrome (últimas 2 versões) como target primário
- NFR34: JWT/session com provisionamento via webhook Hotmart

### Additional Requirements

**Da Arquitetura — Starter Template e Infraestrutura:**
- Starter Template: Monorepo com 3 starters — `create-next-app` (Next.js 16 + shadcn/ui), FastAPI scaffold (SQLModel, JWT, pytest), `adk create` (5 agentes ADK)
- Deploy: GitHub Actions CI/CD → Google Cloud Run (DEV + PROD), pipelines independentes frontend + backend
- Banco de dados: Cloud SQL (PostgreSQL) com Alembic para migrations
- Cache: Cloud Memorystore (Redis 7.2)
- Storage: Google Cloud Storage (GCS) para materiais da biblioteca
- Secrets: Google Secret Manager
- Monitoramento: Cloud Monitoring + Cloud Logging nativo GCP
- State management frontend: TanStack Query (server state) + Zustand (client state)
- UI: shadcn/ui + Tailwind CSS 4 + Radix UI primitives
- Autenticação: JWT com jose (frontend) + python-jose (backend)
- WebSocket: Socket.IO (frontend + backend)
- Validação: Zod (frontend) + Pydantic (backend)
- Health check endpoint: `/api/v1/health` (DB + Redis + Agent Engine check)
- CORS policy: FastAPI CORSMiddleware, origins = frontend URL
- Logging estruturado: structlog JSON → Cloud Logging
- API wrapper padronizado: `{data, error, meta}` em todas as respostas
- Interceptor snake_case ↔ camelCase na fronteira frontend/backend
- Circuit breaker + retry (tenacity) para comunicação com Agent Engine
- Event system interno síncrono para gamificação (service layer)

**Da Arquitetura — Padrões de Integração:**
- Hotmart: Webhooks com validação de assinatura para provisionamento/revogação
- Nelogica: Input manual via operador com validação rigorosa
- Google Agent Engine: SDK integration com circuit breaker e timeout handling
- Aulas ao vivo: iFrame embed de plataforma de streaming
- Chat de suporte: Widget de terceiro embeddado

**Do UX — Requisitos de Interface e Design:**
- Dark theme default com design system completo (tokens de cores, tipografia, espaçamento)
- Layout: header fixo + tabs contextuais (sem sidebar de navegação)
- Skeleton loading para todos os componentes
- Error boundaries por seção (dashboard, agents, education)
- Cada agente tem página dedicada com interação conversacional + proativa
- Gamification sidebar com XP, rank, streak, missões, desafios, leaderboard
- Responsive: mobile-first com Tailwind breakpoints (sm/md/lg/xl)
- 9 componentes custom: AgentCard, AgentPage, NarrativeSummary, PerformanceDashboard, TradeRecommendation, GamificationSidebar, CapitalSchoolSection, OperatorPanel, AdminPanel
- ARIA roles em todos os componentes (role="article", "log", "status", "alert"), aria-live para dados dinâmicos
- Gráficos com descrição textual alternativa e dados tabulares disponíveis
- Lighthouse Accessibility score alvo ≥ 90
- Formulários com labels associados via aria-describedby

### FR Coverage Map

- FR1: Epic 1 - Conta criada via webhook Hotmart
- FR2: Epic 1 - Acesso com credenciais por email
- FR3: Epic 1 - Acesso revogado via webhook
- FR4: Epic 1 - Aceite obrigatório de termos
- FR5: Epic 1 - Assessment inicial de nível
- FR6: Epic 1 - Ambiente configurado por assessment
- FR7: Epic 3 - Ecossistema de agentes exibido
- FR8: Epic 3 - Análise técnica via agente
- FR9: Epic 3 - Leitura de fluxo/volume via agente
- FR10: Epic 3 - Padrões históricos via agente
- FR11: Epic 3 - Recomendações de entrada/saída via agente
- FR12: Epic 3 - Risco adaptativo via agente
- FR13: Epic 3 - Agentes especializados por mercado
- FR14: Epic 3 - Logs de recomendações (auditoria)
- FR15: Epic 3 - Feedback do trader sobre agentes
- FR16: Epic 4 - Modo autônomo
- FR17: Epic 4 - Modo guiado
- FR18: Epic 4 - Alternância entre modos
- FR19: Epic 4 - Probabilidade histórica no modo guiado
- FR20: Epic 5 - Aprendizado com histórico individual
- FR21: Epic 5 - Identificação de padrões de erro
- FR22: Epic 5 - Ajuste personalizado de risco
- FR23: Epic 5 - Evolução progressiva das recomendações
- FR24: Epic 2 - Dashboard carteira vs CDI
- FR25: Epic 2 - Taxa de acertividade dos agentes
- FR26: Epic 2 - Histórico de operações e resultados
- FR27: Epic 2 - Evolução de rank/XP do trader
- FR28: Epic 2 - Dados em tempo real via WebSocket
- FR29: Epic 6 - Aulas ao vivo com "Entrar na Sala"
- FR30: Epic 6 - Gravações de aulas anteriores
- FR31: Epic 6 - Grade da semana
- FR32: Epic 6 - Biblioteca de materiais (PDFs, planilhas)
- FR33: Epic 6 - Conteúdo educacional por nível
- FR34: Epic 6 - Admin CRUD aulas ao vivo
- FR35: Epic 6 - Admin gerencia biblioteca
- FR36: Epic 7 - XP por ações na plataforma
- FR37: Epic 7 - Progressão de ranks
- FR38: Epic 7 - Streak de dias consecutivos
- FR39: Epic 7 - Missões diárias
- FR40: Epic 7 - Desafios semanais
- FR41: Epic 7 - Leaderboard semanal
- FR42: Epic 7 - Admin configura gamificação
- FR43: Epic 8 - Input de dados Nelogica
- FR44: Epic 8 - Validação de dados
- FR45: Epic 8 - Dados integrados nos dashboards
- FR46: Epic 8 - Dados alimentam agentes
- FR47: Epic 9 - Admin CRUD agentes de IA
- FR48: Epic 9 - Admin gerencia cursos/produtos
- FR49: Epic 9 - Dashboard de métricas de negócio
- FR50: Epic 9 - Alertas de métricas críticas
- FR51: Epic 9 - Gestão de usuários
- FR52: Epic 10 - Chat de suporte embeddado
- FR53: Epic 10 - Suporte acessa histórico do trader
- FR54: Epic 10 - Status de atualização de dados
- FR55: Epic 1 - RBAC com 4 roles
- FR56: Epic 1 - Consentimento LGPD
- FR57: Epic 1 - Direito de exclusão LGPD
- FR58: Epic 1 - Portabilidade de dados LGPD
- FR59: Epic 1 - Criptografia de dados financeiros

## Epic List

### Epic 1: Fundação, Autenticação & Onboarding
O trader pode se cadastrar via Hotmart, fazer login, aceitar termos, completar o assessment de nível e ter seu ambiente configurado automaticamente. Inclui RBAC, LGPD e criptografia.
**FRs cobertos:** FR1, FR2, FR3, FR4, FR5, FR6, FR55, FR56, FR57, FR58, FR59

### Epic 2: Dashboard de Performance & Histórico
O trader pode visualizar sua carteira vs CDI, histórico de operações, taxa de acertividade, evolução de rank/XP, e dados em tempo real via WebSocket.
**FRs cobertos:** FR24, FR25, FR26, FR27, FR28

### Epic 3: Ecossistema de Agentes de IA
O trader pode visualizar e interagir com os agentes de IA especializados (análise técnica, fluxo, estatística, execução, risco), com logs de auditoria e feedback.
**FRs cobertos:** FR7, FR8, FR9, FR10, FR11, FR12, FR13, FR14, FR15

### Epic 4: Modos de Operação — Autônomo & Guiado
O trader pode escolher entre modo autônomo (IA opera, trader observa) e modo guiado (IA recomenda com probabilidade, trader executa), alternando livremente.
**FRs cobertos:** FR16, FR17, FR18, FR19

### Epic 5: Aprendizado Individual Adaptativo
O sistema aprende com o histórico individual de cada trader, identifica padrões de erro, ajusta risco e evolui as recomendações progressivamente.
**FRs cobertos:** FR20, FR21, FR22, FR23

### Epic 6: Educação Integrada — Capital School
O trader acessa aulas ao vivo, gravações, grade da semana e biblioteca de materiais. Admin gerencia todo o conteúdo educacional por nível.
**FRs cobertos:** FR29, FR30, FR31, FR32, FR33, FR34, FR35

### Epic 7: Gamificação & Engajamento
O trader acumula XP, progride em ranks, mantém streaks, completa missões diárias e desafios semanais, e compete no leaderboard. Admin configura regras.
**FRs cobertos:** FR36, FR37, FR38, FR39, FR40, FR41, FR42

### Epic 8: Painel do Operador & Input de Dados
O operador insere resultados do bot Nelogica com validação, alimentando dashboards dos traders e o aprendizado dos agentes.
**FRs cobertos:** FR43, FR44, FR45, FR46

### Epic 9: Painel Admin & Inteligência de Negócio
Admin cadastra/gerencia agentes de IA, cursos, produtos e usuários. Dashboard de métricas (MRR, churn, engajamento) com alertas.
**FRs cobertos:** FR47, FR48, FR49, FR50, FR51

### Epic 10: Suporte & Comunicação
Trader acessa chat de suporte embeddado, suporte visualiza histórico do trader, e status de atualização de dados fica visível.
**FRs cobertos:** FR52, FR53, FR54

---

## Epic 1: Fundação, Autenticação & Onboarding

O trader pode se cadastrar via Hotmart, fazer login, aceitar termos, completar o assessment de nível e ter seu ambiente configurado automaticamente. Inclui RBAC, LGPD e criptografia.

### Story 1.1: Setup do Monorepo e Infraestrutura Base

As a equipe de desenvolvimento,
I want o monorepo configurado com os 3 workspaces (frontend Next.js 16, backend FastAPI, agents ADK) e infraestrutura base,
So that tenhamos a fundação técnica para construir todas as features do produto.

**Acceptance Criteria:**

**Given** o repositório está vazio
**When** o setup é executado
**Then** o monorepo contém 3 workspaces: `frontend/` (Next.js 16 + TypeScript + Tailwind 4 + shadcn/ui), `backend/` (FastAPI + SQLModel + Alembic), `agents/` (ADK scaffold)
**And** o frontend roda em `localhost:3000` com dark theme default, header fixo e layout base conforme UX spec
**And** o backend roda em `localhost:8000` com endpoint `/api/v1/health` retornando status de DB, Redis e Agent Engine
**And** CORS está configurado para aceitar requests do frontend
**And** logging estruturado (structlog JSON) está configurado no backend
**And** API responses seguem o wrapper padronizado `{data, error, meta}`
**And** interceptor snake_case ↔ camelCase está configurado na fronteira frontend/backend
**And** Zod (frontend) e Pydantic (backend) estão configurados para validação
**And** GitHub Actions CI/CD possui 2 pipelines (frontend + backend) com build e testes
**And** Docker/Cloud Run configs existem para deploy DEV

### Story 1.2: Provisionamento de Conta via Webhook Hotmart

As a pessoa que comprou a assinatura no Hotmart,
I want minha conta ser criada automaticamente após a compra,
So that eu receba credenciais por email e possa acessar a plataforma imediatamente.

**Acceptance Criteria:**

**Given** uma compra é finalizada no Hotmart
**When** o webhook de compra (`purchase.approved`) é recebido pelo backend
**Then** a assinatura do webhook é validada para prevenir falsificação
**And** uma conta de trader é criada no banco de dados com role "trader" (tabela users criada via migration)
**And** uma senha temporária segura é gerada
**And** um email com credenciais (login + senha temporária) é enviado ao comprador
**And** os dados financeiros são armazenados com criptografia AES-256 em repouso
**And** o provisionamento ocorre em menos de 5 minutos após o webhook
**And** webhooks duplicados são tratados com idempotência (mesma compra não cria conta duplicada)
**And** falhas no processamento são logadas e o webhook é retried automaticamente

### Story 1.3: Login, RBAC e Proteção de Rotas

As a usuário com credenciais válidas,
I want fazer login na plataforma e acessar apenas as áreas permitidas para meu role,
So that eu tenha acesso seguro e apropriado às funcionalidades da plataforma.

**Acceptance Criteria:**

**Given** o usuário possui credenciais válidas (email + senha)
**When** o usuário faz login na página de autenticação
**Then** um JWT é gerado com expiração configurada e refresh token seguro
**And** o frontend armazena o token de forma segura e o envia em todas as requests
**And** o sistema implementa 4 roles com permissões segregadas: trader (acesso ao app), operador (input de dados), admin (gestão completa), suporte (histórico de traders)
**And** rotas do frontend são protegidas — acesso não autorizado redireciona para login
**And** endpoints do backend validam JWT e verificam permissões do role antes de processar
**And** rate limiting está ativo nos endpoints de autenticação
**And** proteções CSRF, XSS prevention e SQL injection prevention estão implementadas
**And** dados financeiros individuais nunca são expostos a outros usuários (isolamento por user_id)
**And** tentativas de login falhas são logadas para auditoria

### Story 1.4: Revogação de Acesso via Webhook Hotmart

As a plataforma,
I want revogar automaticamente o acesso quando uma assinatura é cancelada ou vence,
So that apenas assinantes ativos tenham acesso ao sistema.

**Acceptance Criteria:**

**Given** um trader possui conta ativa na plataforma
**When** o webhook de cancelamento (`purchase.canceled`) ou vencimento (`subscription.expired`) é recebido do Hotmart
**Then** a assinatura do webhook é validada
**And** a conta do trader é marcada como inativa no banco de dados
**And** tokens JWT ativos do trader são invalidados
**And** o trader é redirecionado para uma página informando que o acesso foi revogado
**And** os dados do trader são preservados (não deletados) conforme política LGPD
**And** o evento é logado para auditoria

### Story 1.5: Aceite de Termos e Consentimento LGPD

As a trader que acessa a plataforma pela primeira vez,
I want aceitar os termos de uso e consentir com a coleta de dados,
So that eu esteja ciente dos riscos e a plataforma esteja em conformidade legal.

**Acceptance Criteria:**

**Given** o trader faz login pela primeira vez (ou termos foram atualizados)
**When** a tela de aceite é exibida
**Then** o trader visualiza os termos de uso completos com disclaimer de risco de investimento
**And** o trader visualiza a política de privacidade com detalhes da coleta de dados (LGPD)
**And** o aceite é obrigatório — não é possível acessar a plataforma sem aceitar
**And** checkboxes separados para termos de uso e consentimento LGPD
**And** a data/hora do aceite e versão dos termos são registradas no banco de dados
**And** o trader não é solicitado novamente até que os termos sejam atualizados
**And** formulários seguem padrão de acessibilidade (labels, aria-describedby)

### Story 1.6: Assessment Inicial e Configuração de Ambiente

As a trader que aceitou os termos,
I want completar um assessment que identifique meu nível de experiência,
So that a plataforma configure meu ambiente de forma personalizada.

**Acceptance Criteria:**

**Given** o trader aceitou os termos e ainda não completou o assessment
**When** o trader acessa a plataforma
**Then** o assessment é apresentado automaticamente antes de acessar o dashboard
**And** o assessment classifica o trader em 3 níveis: iniciante, intermediário ou avançado
**And** as perguntas cobrem experiência em trading, conhecimento de mercado e tolerância a risco
**And** o resultado é salvo no perfil do trader
**And** o ambiente é configurado automaticamente baseado no nível: iniciante → modo autônomo default; intermediário → modo guiado default; avançado → escolha livre
**And** o conteúdo educacional é filtrado pelo nível do trader
**And** o trader pode refazer o assessment posteriormente nas configurações do perfil

### Story 1.7: LGPD — Exclusão e Portabilidade de Dados

As a trader,
I want poder solicitar a exclusão dos meus dados pessoais ou exportar meus dados,
So that eu exerça meus direitos conforme a LGPD.

**Acceptance Criteria:**

**Given** o trader está logado na plataforma
**When** o trader acessa as configurações de privacidade
**Then** existe a opção "Solicitar exclusão dos meus dados"
**And** ao solicitar exclusão, o trader recebe confirmação e prazo para processamento
**And** dados pessoais são anonimizados/removidos conforme política de retenção (logs de auditoria de agentes podem ser retidos anonimizados)
**And** existe a opção "Exportar meus dados" (portabilidade)
**And** a exportação gera um arquivo com todos os dados pessoais do trader (perfil, histórico, operações) em formato estruturado (JSON ou CSV)
**And** o download fica disponível por tempo limitado após a geração
**And** todas as solicitações são logadas para auditoria

---

## Epic 2: Dashboard de Performance & Histórico

O trader pode visualizar sua carteira vs CDI, histórico de operações, taxa de acertividade, evolução de rank/XP, e dados em tempo real via WebSocket.

### Story 2.1: Dashboard Principal — Carteira vs CDI e Métricas

As a trader,
I want visualizar minha performance de carteira comparada ao CDI e a taxa de acertividade dos agentes,
So that eu saiba se estou ganhando mais que o benchmark e confie nas recomendações da IA.

**Acceptance Criteria:**

**Given** o trader está logado e acessa o dashboard
**When** a página de dashboard é carregada
**Then** um gráfico de linha exibe a evolução da carteira do trader vs CDI ao longo do tempo
**And** o período é configurável (7d, 30d, 90d, todos)
**And** a taxa de acertividade geral dos agentes é exibida em destaque (% de recomendações com resultado positivo)
**And** um resumo de P&L (lucro/prejuízo) é exibido com valores absolutos e percentuais
**And** o dashboard carrega em menos de 3 segundos
**And** skeleton loading é exibido enquanto os dados carregam
**And** gráficos possuem descrição textual alternativa para acessibilidade
**And** error boundary protege a seção — falha no dashboard não quebra a navegação
**And** componente PerformanceDashboard segue o design system (dark theme, tokens de cor)

### Story 2.2: Histórico de Operações e Resultados

As a trader,
I want consultar o histórico completo das minhas operações com filtros,
So that eu possa analisar meus resultados e entender minha evolução.

**Acceptance Criteria:**

**Given** o trader está logado e acessa a seção de histórico
**When** a página de histórico é carregada
**Then** uma tabela lista todas as operações do trader (data, ativo, mercado, tipo, entrada, saída, resultado, agente responsável)
**And** filtros estão disponíveis: por data (range), por ativo, por mercado (B3, índice, cripto), por resultado (lucro/prejuízo)
**And** ordenação por coluna está disponível
**And** paginação é implementada para grandes volumes de dados
**And** cada operação exibe a recomendação do agente associada (se houver)
**And** exportação dos dados filtrados é possível (CSV)
**And** tabela usa headers acessíveis e navegação por teclado
**And** dados financeiros individuais são isolados — trader vê apenas seus próprios dados

### Story 2.3: Progressão do Trader — Rank, XP e Barra de Evolução

As a trader,
I want ver meu nível, rank, XP acumulado e quanto falta para o próximo nível,
So that eu me sinta motivado a continuar usando a plataforma.

**Acceptance Criteria:**

**Given** o trader está logado
**When** o dashboard é exibido
**Then** o rank atual do trader é exibido (ex: Trader, Analista, etc.)
**And** o XP acumulado é mostrado com valor numérico
**And** uma barra de progressão visual indica quanto falta para o próximo rank
**And** a barra usa aria-valuenow, aria-valuemin, aria-valuemax para acessibilidade
**And** ao atingir um novo rank, uma notificação/animação é exibida
**And** o componente é visível no dashboard e na gamification sidebar

### Story 2.4: Dados em Tempo Real via WebSocket

As a trader,
I want receber atualizações em tempo real nas páginas de interação com agentes,
So that eu veja recomendações e dados atualizados sem precisar recarregar a página.

**Acceptance Criteria:**

**Given** o trader está logado e acessa uma página de interação com agentes
**When** a conexão WebSocket é estabelecida
**Then** o frontend conecta via Socket.IO ao backend com autenticação JWT
**And** dados de agentes (recomendações, status, resultados) são recebidos em tempo real
**And** a latência do WebSocket é inferior a 500ms
**And** indicador visual mostra o status da conexão (conectado/reconectando/offline)
**And** reconexão automática é implementada em caso de desconexão
**And** a conexão WebSocket é encerrada ao sair da página de agentes (não mantida globalmente)
**And** milhares de conexões simultâneas são suportadas pela arquitetura
**And** atualizações em tempo real usam aria-live="polite" para acessibilidade

---

## Epic 3: Ecossistema de Agentes de IA

O trader pode visualizar e interagir com os agentes de IA especializados (análise técnica, fluxo, estatística, execução, risco), com logs de auditoria e feedback.

### Story 3.1: Registry de Agentes e Página do Ecossistema

As a trader,
I want visualizar todos os agentes de IA disponíveis na plataforma com seus status e descrições,
So that eu saiba quais agentes posso usar e o que cada um faz.

**Acceptance Criteria:**

**Given** o trader está logado e acessa a página de agentes
**When** a página do ecossistema é carregada
**Then** cards de agentes são exibidos com: nome, descrição, status (ativo/inativo), ação principal e mercado(s) suportado(s)
**And** o componente AgentCard segue o design system (dark theme, tokens)
**And** cada card é clicável e navega para a página dedicada do agente
**And** agentes inativos são exibidos com visual diferenciado e não são clicáveis
**And** skeleton loading é exibido enquanto os dados carregam
**And** cards usam role="article" e aria-label com nome do agente para acessibilidade
**And** o backend expõe endpoint GET `/api/v1/agents` que retorna a lista de agentes do registry
**And** o registry de agentes é alimentado pelo banco de dados (tabela agents criada via migration)

### Story 3.2: Integração com Google Agent Engine e Comunicação Base

As a plataforma,
I want uma camada de comunicação robusta com o Google Agent Engine,
So that todos os agentes possam ser invocados de forma confiável com tratamento de falhas.

**Acceptance Criteria:**

**Given** o backend precisa invocar um agente no Agent Engine
**When** uma requisição é feita ao serviço de agentes
**Then** o `agent_service.py` se comunica com o Agent Engine via SDK oficial
**And** circuit breaker está implementado (tenacity) — após N falhas consecutivas, o circuito abre e retorna degradação graciosa
**And** timeout handling está configurado por agente (agentes podem ter latências diferentes)
**And** retry automático com backoff exponencial para falhas transientes
**And** cada invocação é logada com: agente, input, output, latência, status
**And** agente indisponível retorna mensagem amigável ao trader sem quebrar a plataforma (NFR25 — degradação graciosa)
**And** indicador de progresso é exibido no frontend durante processamento do agente (NFR7)
**And** o serviço suporta chamadas concorrentes a diferentes agentes

### Story 3.3: Agente de Análise Técnica

As a trader,
I want interagir com o agente de análise técnica para receber análises automatizadas de ativos,
So that eu tenha insights técnicos profissionais sem precisar analisar gráficos sozinho.

**Acceptance Criteria:**

**Given** o trader acessa a página dedicada do agente de análise técnica
**When** o trader seleciona um ativo e mercado (B3, índice ou cripto)
**Then** o agente ADK de análise técnica é invocado via Agent Engine
**And** a página exibe interação conversacional (componente AgentPage) com a análise em tempo real via WebSocket
**And** a análise inclui: tendência, suportes/resistências, indicadores relevantes e conclusão
**And** o trader pode fazer perguntas complementares ao agente (interação conversacional)
**And** a análise é específica por mercado (B3, índice, cripto conforme FR13)
**And** indicador de progresso é exibido durante processamento
**And** a recomendação é logada automaticamente (preparando para Story 3.8)

### Story 3.4: Agente de Fluxo de Ordens e Volume

As a trader,
I want interagir com o agente de fluxo de ordens para entender a pressão compradora/vendedora,
So that eu tome decisões mais informadas baseadas em dados de fluxo real.

**Acceptance Criteria:**

**Given** o trader acessa a página dedicada do agente de fluxo
**When** o trader seleciona um ativo e mercado
**Then** o agente ADK de fluxo é invocado via Agent Engine
**And** a página exibe análise de fluxo de ordens, volume, e pressão compradora vs vendedora
**And** interação conversacional permite perguntas complementares
**And** a análise é específica por mercado (FR13)
**And** indicador de progresso durante processamento
**And** a recomendação é logada automaticamente

### Story 3.5: Agente de Padrões Históricos e Probabilidades

As a trader,
I want consultar o agente de padrões históricos para ver probabilidades baseadas em dados passados,
So that eu entenda a probabilidade estatística de sucesso antes de operar.

**Acceptance Criteria:**

**Given** o trader acessa a página dedicada do agente de padrões históricos
**When** o trader seleciona um ativo, mercado e tipo de operação
**Then** o agente ADK de estatística é invocado via Agent Engine
**And** a análise inclui: padrões identificados, frequência de ocorrência, probabilidade de sucesso e contexto histórico
**And** probabilidades são exibidas de forma clara (ex: "73% de acerto em condições similares")
**And** interação conversacional permite aprofundar a análise
**And** a análise é específica por mercado (FR13)
**And** a recomendação é logada automaticamente

### Story 3.6: Agente de Execução Inteligente

As a trader,
I want receber recomendações otimizadas de entrada e saída via agente de execução,
So that eu saiba exatamente quando e a que preço entrar e sair de uma operação.

**Acceptance Criteria:**

**Given** o trader acessa a página dedicada do agente de execução
**When** o trader solicita recomendação para um ativo e mercado
**Then** o agente ADK de execução é invocado via Agent Engine
**And** a recomendação inclui: ponto de entrada, stop loss, alvo(s) de saída, tamanho da posição sugerido e justificativa
**And** a recomendação usa dados dos demais agentes (análise técnica, fluxo, estatística) quando disponíveis
**And** interação conversacional permite ajustar parâmetros
**And** o componente TradeRecommendation exibe a recomendação de forma estruturada
**And** recomendações novas usam role="alert" para acessibilidade
**And** a recomendação é logada automaticamente

### Story 3.7: Agente de Gestão de Risco Adaptativa

As a trader,
I want que o agente de risco ajuste dinamicamente minha exposição por operação e mercado,
So that meu capital seja protegido automaticamente contra perdas excessivas.

**Acceptance Criteria:**

**Given** o trader acessa a página dedicada do agente de gestão de risco
**When** o agente analisa o perfil e operações do trader
**Then** o agente ADK de risco é invocado via Agent Engine
**And** o agente calcula e exibe: exposição atual, risco por operação, limite recomendado e ajustes sugeridos
**And** o risco é ajustado dinamicamente por tipo de operação e mercado (FR13)
**And** alertas são exibidos quando o trader excede limites de risco recomendados
**And** interação conversacional permite perguntas sobre os limites
**And** a análise é logada automaticamente

### Story 3.8: Auditoria de Recomendações e Feedback do Trader

As a trader,
I want que todas as recomendações dos agentes sejam auditadas e eu possa dar feedback sobre a qualidade,
So that exista rastreabilidade completa e o sistema melhore com minha avaliação.

**Acceptance Criteria:**

**Given** um agente gera uma recomendação
**When** a recomendação é processada
**Then** um log imutável é criado com: timestamp, agente, input data, decisão, justificativa, e resultado (quando disponível)
**And** logs são armazenados em tabela de auditoria (audit_logs) com proteção contra alteração
**And** logs incluem ações administrativas além de recomendações de agentes
**And** o trader pode dar feedback (thumbs up/down + comentário opcional) em cada recomendação
**And** o feedback é associado ao log da recomendação
**And** o feedback é salvo no banco e disponível para análise
**And** o suporte pode consultar logs de auditoria de um trader específico (preparando Epic 10)

---

## Epic 4: Modos de Operação — Autônomo & Guiado

O trader pode escolher entre modo autônomo (IA opera, trader observa) e modo guiado (IA recomenda com probabilidade, trader executa), alternando livremente.

### Story 4.1: Modo Autônomo — IA Opera, Trader Observa

As a trader,
I want operar no modo autônomo onde a IA executa decisões e eu apenas observo,
So that eu possa multiplicar meu capital sem precisar operar ativamente.

**Acceptance Criteria:**

**Given** o trader está com modo autônomo ativado
**When** o trader acessa o dashboard de operações
**Then** os agentes operam proativamente — gerando análises e recomendações de forma contínua sem input do trader
**And** o dashboard exibe em tempo real as operações em andamento (via WebSocket)
**And** cada operação mostra: ativo, mercado, entrada, stop, alvo, status, agente responsável
**And** o trader pode visualizar a justificativa de cada operação (por que a IA decidiu)
**And** notificações são exibidas quando operações relevantes ocorrem (entrada, saída, alvo atingido)
**And** o componente NarrativeSummary apresenta um resumo em linguagem natural das ações dos agentes
**And** o trader NÃO precisa tomar nenhuma ação — apenas observar

### Story 4.2: Modo Guiado — IA Recomenda, Trader Executa

As a trader,
I want operar no modo guiado onde a IA recomenda ações específicas com probabilidade e eu decido executar,
So that eu mantenha controle das decisões enquanto recebo orientação profissional da IA.

**Acceptance Criteria:**

**Given** o trader está com modo guiado ativado
**When** um agente gera uma recomendação
**Then** a recomendação é exibida de forma estruturada: "Compre [ATIVO] a R$ [PREÇO], stop R$ [STOP], alvo R$ [ALVO]"
**And** a probabilidade histórica de acerto é exibida (ex: "Probabilidade histórica: 73%") conforme FR19
**And** uma explicação clara acompanha cada recomendação (por que esta operação, quais indicadores suportam)
**And** o trader pode aceitar ou rejeitar a recomendação
**And** a decisão do trader (aceitar/rejeitar) é registrada no sistema
**And** recomendações são apresentadas de forma não-intrusiva — o trader decide quando agir
**And** o componente TradeRecommendation exibe recomendações com role="alert" para acessibilidade

### Story 4.3: Alternância entre Modos e Preferências

As a trader,
I want alternar livremente entre modo autônomo e guiado,
So that eu escolha o modo de operação que melhor se adapta ao meu momento.

**Acceptance Criteria:**

**Given** o trader está logado e em qualquer modo de operação
**When** o trader acessa as configurações de modo de operação
**Then** um toggle/switch permite alternar entre modo autônomo e modo guiado
**And** a mudança é aplicada imediatamente sem necessidade de reload
**And** o modo selecionado é persistido no perfil do trader
**And** o modo default é definido pelo assessment inicial (Story 1.6): iniciante → autônomo, intermediário → guiado
**And** ao alternar, uma breve explicação do modo selecionado é exibida
**And** operações em andamento não são afetadas pela mudança de modo

---

## Epic 5: Aprendizado Individual Adaptativo

O sistema aprende com o histórico individual de cada trader, identifica padrões de erro, ajusta risco e evolui as recomendações progressivamente.

### Story 5.1: Coleta e Análise de Histórico Individual

As a plataforma,
I want coletar e analisar o histórico de operações de cada trader individualmente,
So that o sistema construa um perfil comportamental único para cada usuário.

**Acceptance Criteria:**

**Given** o trader utiliza a plataforma e acumula operações
**When** o sistema processa o histórico do trader
**Then** cada operação (aceita, rejeitada, resultado) é armazenada no perfil individual do trader
**And** o sistema calcula métricas individuais: taxa de acerto, P&L médio, tempo médio de operação, mercados preferidos
**And** o perfil comportamental é atualizado após cada operação
**And** dados individuais são isolados — nenhum trader acessa dados de outro
**And** o histórico está disponível para os agentes de IA via API interna
**And** o processamento não impacta a performance do sistema (pode ser assíncrono)

### Story 5.2: Identificação de Padrões de Erro

As a trader,
I want que o sistema identifique meus padrões de erro recorrentes,
So that eu possa corrigir comportamentos que causam prejuízo.

**Acceptance Criteria:**

**Given** o trader possui histórico suficiente de operações (mínimo configurável)
**When** o sistema analisa o histórico individual
**Then** padrões de erro são identificados (ex: "segura posições perdedoras 40% mais tempo que o recomendado")
**And** os padrões são categorizados: emocional (medo, ganância), técnico (entrada errada, stop mal posicionado), gestão (posição grande demais)
**And** o trader recebe insights sobre seus padrões de erro no dashboard ou na página do agente de risco
**And** cada insight inclui: descrição do padrão, frequência de ocorrência, impacto no P&L, sugestão de correção
**And** os insights são apresentados de forma construtiva (não punitiva)
**And** os padrões identificados alimentam o agente de gestão de risco para ajustes automáticos

### Story 5.3: Ajuste Personalizado de Risco por Comportamento

As a trader,
I want que o agente de risco ajuste suas recomendações baseado no meu comportamento individual,
So that o sistema compense minhas fraquezas e proteja meu capital de forma personalizada.

**Acceptance Criteria:**

**Given** o sistema identificou padrões de erro do trader
**When** o agente de risco gera recomendações
**Then** os limites de risco são ajustados individualmente baseados no perfil comportamental
**And** ex: trader que segura perdas → stop mais apertado automaticamente
**And** ex: trader que opera posições grandes → tamanho sugerido menor
**And** os ajustes são transparentes — o trader pode ver por que o limite foi ajustado
**And** o trader pode aceitar ou sobrescrever os ajustes (com aviso de risco)
**And** os ajustes evoluem ao longo do tempo conforme o trader melhora

### Story 5.4: Evolução Progressiva das Recomendações

As a trader,
I want que as recomendações dos agentes se tornem mais precisas e personalizadas ao longo do tempo,
So that minha experiência na plataforma melhore continuamente.

**Acceptance Criteria:**

**Given** o trader usa a plataforma por um período significativo
**When** os agentes geram recomendações
**Then** as recomendações consideram o perfil individual do trader (mercados preferidos, nível de risco, horários de operação)
**And** a acertividade das recomendações é monitorada por trader e por agente
**And** o sistema prioriza tipos de operação e mercados onde o trader tem melhor performance
**And** o feedback do trader (Story 3.8) influencia a calibração das recomendações
**And** uma métrica de "personalização" é visível ao trader (ex: "Recomendações calibradas com base em 150 operações")
**And** a evolução é mensurável — taxa de acerto deve melhorar ao longo do tempo

---

## Epic 6: Educação Integrada — Capital School

O trader acessa aulas ao vivo, gravações, grade da semana e biblioteca de materiais. Admin gerencia todo o conteúdo educacional por nível.

### Story 6.1: Grade da Semana e Aulas ao Vivo

As a trader,
I want ver a grade de aulas da semana e entrar em aulas ao vivo,
So that eu aprenda sobre o mercado financeiro com profissionais em tempo real.

**Acceptance Criteria:**

**Given** o trader acessa a seção Capital School
**When** a grade da semana é carregada
**Then** todas as aulas programadas são exibidas com: título, professor, categoria, horário, duração
**And** aulas são organizadas por dia da semana em formato visual claro
**And** aulas ao vivo em andamento exibem botão "Entrar na Sala" em destaque
**And** ao clicar "Entrar na Sala", um iFrame embed da plataforma de streaming é aberto
**And** botão "Entrar na Sala" possui aria-label descritivo e iFrame tem atributo title
**And** aulas futuras exibem countdown ou horário
**And** aulas passadas redirecionam para a gravação (se disponível)
**And** conteúdo é filtrado pelo nível do trader (iniciante/intermediário/avançado) conforme FR33
**And** o componente CapitalSchoolSection segue o design system

### Story 6.2: Gravações de Aulas Anteriores

As a trader,
I want acessar gravações de aulas que já aconteceram,
So that eu possa assistir ao conteúdo no meu próprio ritmo.

**Acceptance Criteria:**

**Given** o trader acessa a seção de gravações
**When** a lista de gravações é carregada
**Then** gravações são listadas com: título, professor, categoria, data, duração
**And** filtros estão disponíveis: por categoria, por professor, por data
**And** o vídeo é reproduzido via iFrame embed na própria plataforma
**And** gravações são filtradas pelo nível do trader
**And** busca por texto (título, professor) está disponível
**And** paginação para grandes volumes de gravações

### Story 6.3: Biblioteca de Materiais — PDFs e Planilhas

As a trader,
I want acessar uma biblioteca de materiais educacionais para download,
So that eu tenha recursos complementares para estudo offline.

**Acceptance Criteria:**

**Given** o trader acessa a biblioteca de materiais
**When** a lista de materiais é carregada
**Then** materiais são listados com: título, tipo (PDF/planilha), descrição, data de publicação, tamanho
**And** filtros por tipo de material e por nível do trader estão disponíveis
**And** o trader pode fazer download de PDFs e planilhas Excel
**And** arquivos são servidos via Google Cloud Storage com URLs assinadas (segurança)
**And** materiais são filtrados pelo nível do trader conforme FR33
**And** busca por texto (título, descrição) está disponível

### Story 6.4: Admin — CRUD de Aulas ao Vivo e Gravações

As a admin,
I want cadastrar, editar e remover aulas ao vivo e suas gravações,
So that eu possa gerenciar o conteúdo educacional da plataforma.

**Acceptance Criteria:**

**Given** o admin está logado e acessa o painel de gestão de educação
**When** o admin cria/edita uma aula
**Then** o formulário permite preencher: título, professor, categoria, horário, duração, nível (iniciante/intermediário/avançado), link da sala ao vivo
**And** o admin pode adicionar/editar/remover a URL da gravação após a aula
**And** validação de campos obrigatórios com mensagens de erro claras
**And** o admin pode ativar/desativar aulas sem deletá-las
**And** alterações são refletidas imediatamente na grade e listagem dos traders
**And** formulários seguem padrão de acessibilidade (labels, aria-describedby)
**And** o admin pode configurar para quais níveis cada aula é visível

### Story 6.5: Admin — Gestão da Biblioteca de Materiais

As a admin,
I want fazer upload e gerenciar materiais da biblioteca (PDFs, planilhas),
So that traders tenham acesso a conteúdo educacional complementar atualizado.

**Acceptance Criteria:**

**Given** o admin está logado e acessa a gestão da biblioteca
**When** o admin faz upload de um material
**Then** o formulário permite: título, descrição, tipo, nível do trader, e arquivo (PDF ou planilha Excel)
**And** o arquivo é enviado para Google Cloud Storage
**And** validação de tipo de arquivo (apenas PDF e Excel/XLSX aceitos)
**And** limite de tamanho de arquivo é validado
**And** o admin pode editar metadados e substituir o arquivo
**And** o admin pode remover materiais (soft delete)
**And** lista de materiais exibe: título, tipo, tamanho, data upload, downloads

---

## Epic 7: Gamificação & Engajamento

O trader acumula XP, progride em ranks, mantém streaks, completa missões diárias e desafios semanais, e compete no leaderboard. Admin configura regras.

### Story 7.1: Sistema de XP e Progressão de Ranks

As a trader,
I want acumular XP ao usar a plataforma e progredir em ranks,
So that eu me sinta recompensado e motivado a continuar usando o sistema.

**Acceptance Criteria:**

**Given** o trader realiza ações na plataforma
**When** uma ação elegível é completada (usar IA, assistir aula, analisar gráfico)
**Then** XP é concedido conforme regras configuráveis (tabela de pontos por ação)
**And** o XP acumulado é atualizado em tempo real na gamification sidebar
**And** ao atingir threshold de XP, o trader sobe de rank (Trader → Analista → níveis superiores)
**And** a progressão de rank é notificada ao trader com destaque visual
**And** o event system interno síncrono dispara eventos de XP (service layer)
**And** tabelas de gamificação são criadas via migration (user_xp, ranks, xp_events)
**And** a gamification sidebar exibe: XP total, rank atual, barra de progressão

### Story 7.2: Streaks de Dias Consecutivos

As a trader,
I want manter uma sequência de dias consecutivos de acesso com indicador visual,
So that eu tenha motivação para acessar a plataforma diariamente.

**Acceptance Criteria:**

**Given** o trader acessa a plataforma
**When** o login diário é registrado
**Then** o streak de dias consecutivos é incrementado
**And** indicador visual de streak é exibido na gamification sidebar (ex: chama com número de dias)
**And** se o trader não acessar em um dia, o streak é resetado para zero
**And** streak de N dias concede XP bônus conforme regras configuráveis
**And** milestones de streak (7 dias, 30 dias, etc.) geram recompensa extra e notificação

### Story 7.3: Missões Diárias e Desafios Semanais

As a trader,
I want receber missões diárias e desafios semanais com recompensas de XP,
So that eu tenha objetivos claros e diários para me engajar com a plataforma.

**Acceptance Criteria:**

**Given** o trader acessa a plataforma em um novo dia
**When** as missões diárias são carregadas
**Then** uma lista de missões do dia é exibida (ex: "Usar uma IA hoje", "Ver aula", "Analisar gráfico")
**And** cada missão exibe: descrição, recompensa de XP, status (pendente/concluída)
**And** ao completar uma missão, XP é concedido automaticamente e o status atualiza
**And** desafios semanais são exibidos com metas maiores (ex: "Usar 5 IAs diferentes", "7 dias de sequência")
**And** desafios semanais concedem recompensas maiores de XP
**And** progresso dos desafios semanais é exibido com barra de progresso
**And** missões e desafios são configurados pelo admin (Story 7.5)
**And** missões e desafios são exibidos na gamification sidebar

### Story 7.4: Leaderboard Semanal

As a trader,
I want ver minha posição no ranking semanal entre os Top 50 usuários,
So that eu tenha motivação competitiva para usar mais a plataforma.

**Acceptance Criteria:**

**Given** o trader acessa o leaderboard
**When** o ranking semanal é carregado
**Then** os Top 50 traders são listados por XP acumulado na semana
**And** a posição do trader logado é destacada
**And** cada entrada mostra: posição, nome/apelido, XP da semana, rank
**And** o leaderboard reseta semanalmente (toda segunda-feira)
**And** dados pessoais são protegidos — apenas apelido e rank são exibidos
**And** leaderboard usa role="table" com headers acessíveis
**And** o trader pode optar por não aparecer no leaderboard (privacidade)

### Story 7.5: Admin — Configuração de Gamificação

As a admin,
I want configurar missões diárias, desafios semanais e regras de XP,
So that eu possa ajustar o sistema de engajamento conforme a estratégia do produto.

**Acceptance Criteria:**

**Given** o admin acessa a seção de gamificação no painel admin
**When** o admin configura as regras
**Then** o admin pode criar/editar/remover missões diárias (descrição, ação requerida, XP de recompensa)
**And** o admin pode criar/editar/remover desafios semanais (descrição, meta, XP de recompensa)
**And** o admin pode configurar a tabela de pontos por ação (usar IA = X XP, assistir aula = Y XP, etc.)
**And** o admin pode configurar thresholds de rank (Trader = 0 XP, Analista = 1000 XP, etc.)
**And** o admin pode configurar bônus de streak (7 dias = X XP extra, etc.)
**And** alterações são aplicadas imediatamente

---

## Epic 8: Painel do Operador & Input de Dados

O operador insere resultados do bot Nelogica com validação, alimentando dashboards dos traders e o aprendizado dos agentes.

### Story 8.1: Formulário de Input de Dados Nelogica

As a operador,
I want inserir os resultados do bot Nelogica via formulário dedicado,
So that os dados reais de operação alimentem a plataforma.

**Acceptance Criteria:**

**Given** o operador está logado com role "operador" e acessa o painel de input
**When** o operador preenche o formulário de dados
**Then** o formulário permite inserir: ativo, mercado (B3/índice/cripto), tipo de operação, preço de entrada, preço de saída, volume, timestamp, P&L
**And** múltiplas operações podem ser inseridas em batch (formulário repetível ou importação)
**And** o componente OperatorPanel segue o design system
**And** formulários possuem labels, validação inline e mensagens de erro via aria-describedby
**And** dados são salvos em tabela dedicada (operations) via migration
**And** confirmação visual após inserção bem-sucedida

### Story 8.2: Validação Rigorosa de Dados

As a operador,
I want que os dados inseridos sejam validados rigorosamente,
So that dados incorretos não contaminem os dashboards e o aprendizado dos agentes.

**Acceptance Criteria:**

**Given** o operador submete dados de operação
**When** o backend processa a submissão
**Then** validação de valores numéricos (preço > 0, volume > 0, P&L calculado corretamente)
**And** validação de ativos (ativo deve existir no mercado selecionado)
**And** validação de timestamps (data/hora válidos, não no futuro, dentro do horário do mercado para B3/índice)
**And** validação de duplicatas (mesma operação não pode ser inserida duas vezes)
**And** erros de validação retornam mensagens claras e específicas por campo
**And** dados inválidos não são persistidos
**And** log de tentativas de inserção (válidas e inválidas) para auditoria

### Story 8.3: Integração de Dados com Dashboards e Agentes

As a plataforma,
I want que os dados inseridos pelo operador alimentem os dashboards dos traders e o sistema de aprendizado dos agentes,
So that traders vejam resultados atualizados e os agentes melhorem suas recomendações.

**Acceptance Criteria:**

**Given** dados de operação foram inseridos e validados pelo operador
**When** os dados são processados pelo sistema
**Then** os dashboards de performance de todos os traders são atualizados com os novos resultados
**And** o comparativo carteira vs CDI é recalculado
**And** a taxa de acertividade dos agentes é atualizada com base nos resultados reais
**And** os dados alimentam o sistema de aprendizado individual dos agentes (perfil comportamental)
**And** o status de "última atualização de dados" é atualizado e visível aos traders (FR54)
**And** o processamento é assíncrono para não bloquear o operador
**And** notificação é exibida aos traders quando novos dados estão disponíveis

---

## Epic 9: Painel Admin & Inteligência de Negócio

Admin cadastra/gerencia agentes de IA, cursos, produtos e usuários. Dashboard de métricas (MRR, churn, engajamento) com alertas.

### Story 9.1: CRUD de Agentes de IA

As a admin,
I want cadastrar, editar, ativar/desativar e remover agentes de IA na plataforma,
So that eu possa expandir e gerenciar o ecossistema de agentes dinamicamente.

**Acceptance Criteria:**

**Given** o admin acessa a gestão de agentes no painel admin
**When** o admin cria/edita um agente
**Then** o formulário permite: nome, descrição, tipo, mercados suportados (B3/índice/cripto), configurações do Agent Engine, status (ativo/inativo)
**And** o admin pode ativar/desativar agentes sem deletá-los
**And** agentes desativados não aparecem como clicáveis para os traders
**And** o admin pode remover agentes (soft delete)
**And** o registry de agentes é atualizado imediatamente
**And** o componente AdminPanel segue o design system
**And** validação de campos obrigatórios com mensagens claras
**And** log de auditoria registra todas as alterações em agentes

### Story 9.2: Gestão de Cursos e Produtos

As a admin,
I want gerenciar o catálogo de cursos e produtos da plataforma,
So that eu possa organizar e atualizar a oferta educacional.

**Acceptance Criteria:**

**Given** o admin acessa a gestão de cursos no painel admin
**When** o admin cria/edita um curso ou produto
**Then** o formulário permite: título, descrição, categoria, nível alvo, status (ativo/inativo)
**And** o admin pode associar aulas e materiais a cursos
**And** o admin pode ordenar e reorganizar cursos
**And** cursos inativos não são visíveis para traders
**And** validação de campos obrigatórios

### Story 9.3: Dashboard de Métricas de Negócio

As a admin,
I want visualizar métricas de negócio em um dashboard centralizado,
So that eu possa acompanhar a saúde do produto e tomar decisões baseadas em dados.

**Acceptance Criteria:**

**Given** o admin acessa o dashboard de métricas
**When** o dashboard é carregado
**Then** as seguintes métricas são exibidas: MRR (receita recorrente mensal), total de assinantes ativos, churn mensal (%), DAU/MAU (engajamento), novos assinantes no período
**And** métricas são calculadas com base nos dados de webhooks Hotmart e analytics de uso
**And** gráficos de tendência mostram evolução ao longo do tempo
**And** filtros por período estão disponíveis (7d, 30d, 90d)
**And** o dashboard carrega em menos de 3 segundos
**And** skeleton loading durante carregamento

### Story 9.4: Alertas de Métricas Críticas

As a admin,
I want receber alertas quando métricas atingem limites críticos,
So that eu possa agir preventivamente antes que problemas se agravem.

**Acceptance Criteria:**

**Given** métricas de negócio são monitoradas continuamente
**When** uma métrica atinge um limite configurável (ex: churn > 5%, DAU/MAU < 30%)
**Then** um alerta visual é exibido no dashboard admin com destaque
**And** o alerta inclui: métrica, valor atual, limite configurado, tendência
**And** alertas usam role="alert" para acessibilidade
**And** histórico de alertas é mantido para referência
**And** o admin pode configurar thresholds de alerta por métrica

### Story 9.5: Visualização e Gestão de Usuários

As a admin,
I want visualizar e gerenciar os usuários da plataforma,
So that eu possa administrar contas, roles e resolver problemas.

**Acceptance Criteria:**

**Given** o admin acessa a gestão de usuários
**When** a lista de usuários é carregada
**Then** tabela exibe: nome, email, role, nível (assessment), status (ativo/inativo), data de cadastro, último acesso
**And** filtros por role, status, nível e data de cadastro estão disponíveis
**And** busca por nome ou email está disponível
**And** o admin pode alterar o role de um usuário (com log de auditoria)
**And** o admin pode ativar/desativar contas manualmente
**And** o admin pode visualizar detalhes do usuário (mas NÃO dados financeiros individuais de operação)
**And** paginação para grandes volumes de usuários

---

## Epic 10: Suporte & Comunicação

Trader acessa chat de suporte embeddado, suporte visualiza histórico do trader, e status de atualização de dados fica visível.

### Story 10.1: Chat de Suporte Embeddado

As a trader,
I want acessar um chat de suporte diretamente na plataforma,
So that eu possa resolver dúvidas e problemas sem sair do sistema.

**Acceptance Criteria:**

**Given** o trader está logado na plataforma
**When** o trader clica no botão de suporte
**Then** um widget de chat de terceiro é aberto (embeddado via script/iframe)
**And** o widget é acessível em todas as páginas da plataforma
**And** o trader pode enviar mensagens e receber respostas
**And** o chat possui role="log" e mensagens com aria-live="polite" para acessibilidade
**And** o widget não interfere com a navegação principal
**And** dados sensíveis do trader NÃO são automaticamente enviados ao chat (privacidade)

### Story 10.2: Acesso ao Histórico do Trader pelo Suporte

As a atendente de suporte,
I want acessar o histórico de operações e recomendações de um trader,
So that eu possa entender o contexto e resolver problemas de forma eficiente.

**Acceptance Criteria:**

**Given** o atendente está logado com role "suporte"
**When** o atendente busca um trader por nome ou email
**Then** o histórico do trader é exibido: operações recentes, recomendações dos agentes, logs de auditoria
**And** o atendente pode ver o nível, modo de operação e status da conta
**And** o atendente NÃO pode alterar dados ou configurações do trader (somente leitura)
**And** o acesso do suporte é logado para auditoria
**And** dados financeiros detalhados (valores exatos de P&L) podem ter acesso restrito conforme configuração

### Story 10.3: Status de Atualização de Dados

As a trader,
I want ver quando os dados da plataforma foram atualizados pela última vez,
So that eu saiba se estou vendo informações atuais ou se preciso aguardar nova atualização.

**Acceptance Criteria:**

**Given** o trader está logado e visualiza o dashboard ou páginas de agentes
**When** os dados são exibidos
**Then** um indicador de "Última atualização" é visível com data e hora
**And** o status indica se os dados do dia já foram inseridos pelo operador ou se estão pendentes
**And** se dados estão pendentes, uma mensagem informativa é exibida (ex: "Dados de hoje serão atualizados quando o operador completar o input diário")
**And** o indicador usa role="status" e aria-live="polite" para acessibilidade
**And** o indicador é atualizado automaticamente quando novos dados são processados
