---
stepsCompleted: [step-01-validate-prerequisites, step-02-design-epics]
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
