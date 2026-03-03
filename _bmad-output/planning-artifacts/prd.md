---
stepsCompleted: [step-01-init, step-02-discovery, step-02b-vision, step-02c-executive-summary, step-03-success, step-04-journeys, step-05-domain, step-06-innovation, step-07-project-type, step-08-scoping, step-09-functional, step-10-nonfunctional, step-11-polish]
inputDocuments: [product-brief-ai-finance-app-2026-03-02.md]
workflowType: 'prd'
documentCounts:
  briefs: 1
  research: 0
  brainstorming: 0
  projectDocs: 0
  projectContext: 0
classification:
  projectType: Web App (SaaS B2C)
  domain: Fintech
  complexity: high
  projectContext: greenfield
  billing: Hotmart (external) - webhooks for purchase/cancellation/expiration
---

# Product Requirements Document - ai-finance-app

**Author:** Alex
**Date:** 2026-03-02

## Executive Summary

O ai-finance-app é uma plataforma web B2C de inteligência artificial para o mercado financeiro brasileiro que transforma traders em investidores. O produto resolve uma falha estrutural do mercado: plataformas de trading oferecem ferramentas sem orientação, cursos ensinam teoria sem suporte na execução, e bots automatizam entradas sem otimizar saídas. O resultado é um ciclo de perda e desistência que afeta massivamente quem entra na bolsa.

A plataforma integra agentes de IA especializados (cadastráveis via admin) desenvolvidos em ADK com deploy no Google Agent Engine. Opera em dois modos: autônomo (IA executa, trader observa) e guiado ("faça isso agora"). O sistema aprende com o histórico individual do trader, identifica padrões de erro e ajusta risco dinamicamente. Educação integrada via aulas ao vivo, gravações e biblioteca de materiais (PDFs, planilhas). Gamificação com XP, ranks, streaks, missões e leaderboard impulsiona engajamento. Mercados MVP: B3 (ações), índice e cripto.

Modelo B2C com assinatura de R$ 299/mês via Hotmart. Metas: 10.000 usuários no 2º trimestre, R$ 5M MRR, churn 3-5%, performance da carteira recomendada 1.5x CDI.

### O Diferencial

O diferencial não é a automação — é o **resultado que surpreende**. Os agentes entregam análises e execuções que o trader sozinho não pensaria, com resultados acima do esperado. Enquanto concorrentes tratam IA como ferramenta auxiliar (alertas, indicadores), o ai-finance-app posiciona a IA como **operador principal**. O trader deixa de operar e passa a investir — seu dia a dia se resume a observar ganhos e aportar mais capital.

Nenhuma solução conhecida no mercado brasileiro ou global combina educação embeddada + agentes de IA autônomos + operação automatizada + aprendizado individual em uma única plataforma comercial B2C para traders. É a primeira plataforma comercial que entrega agentes de IA como funcionalidade core para operação financeira.

**Posicionamento competitivo:**
- **Mercado brasileiro:** Não existe plataforma B2C com agentes de IA agenticos para operação financeira
- **Mercado global:** QuantConnect, Alpaca, TradeStation focam em quant traders técnicos — não democratizam via IA para iniciantes
- **Segmento atacado:** Pessoas que querem multiplicar capital sem operar ativamente

## Project Classification

| Atributo | Valor |
|----------|-------|
| Tipo | Web App (SaaS B2C) — SPA |
| Domínio | Fintech — trading, investimentos, criptomoedas |
| Complexidade | Alta — mercado regulado, dados sensíveis, risco real de capital |
| Contexto | Greenfield — produto novo, construção do zero |
| Billing | Hotmart (externo) — webhooks compra/cancelamento/vencimento |
| Stack de IA | ADK + Google Agent Engine |
| Dados operacionais | Input manual de resultados do bot Nelogica via operador |
| Timeline | 1 semana (desenvolvimento via agentes de IA) |
| SEO | Não aplicável — produto fechado com login obrigatório |

## Success Criteria

### User Success

- **Lucratividade:** Carteira recomendada atinge 1.5x CDI em 30 dias
- **Acertividade dos agentes:** Mínimo 70% nas recomendações de entrada e saída
- **Redução de perdas:** Diminuição progressiva de operações com prejuízo ao longo do tempo
- **Confiança operacional:** Trader opera sem decisões emocionais, confiando no sistema
- **Primeiro resultado positivo:** Dentro dos primeiros 30 dias de uso

### Business Success

- **MRR:** R$ 5M como meta de escala
- **Usuários ativos:** 10.000 assinantes até 2º trimestre pós-lançamento
- **Retenção:** Churn mensal 3-5% (abaixo de 3% = product-market fit forte)
- **Engajamento:** DAU/MAU > 40%
- **Satisfação:** NPS > 50
- **Conversão:** Trial → pago > 15%
- **Sinal de alerta:** Base estagnada ou zero aquisição = correção imediata

### Technical Success

- **Acertividade dos agentes:** >= 70%
- **Feedback loop:** Sistema de feedback integrado para medir qualidade percebida dos agentes
- **Aprendizado adaptativo:** Melhoria mensurável na personalização por usuário ao longo do tempo
- **Disponibilidade:** 99.9% uptime — B3 (10h-17h) + 24/7 cripto
- **Hotmart:** Webhooks funcionando com < 5min de latência para provisionamento
- **Input Nelogica:** Interface de operador funcional com validação de dados

### Measurable Outcomes

| Outcome | Meta | Timeframe | Medição |
|---------|------|-----------|---------|
| Lucratividade vs CDI | 1.5x CDI | 30 dias | Dashboard de carteira |
| Acertividade agentes | >= 70% | Contínuo | Tracking de recomendações |
| Usuários ativos | 10.000 | 2º trimestre | Base de assinantes |
| MRR | R$ 5M | Acelerado | Hotmart + analytics |
| Churn | 3-5% | Mensal | Cancelamentos / base |
| NPS | > 50 | Trimestral | Pesquisa in-app |
| DAU/MAU | > 40% | Contínuo | Analytics de uso |

## Product Scope & Phased Development

### MVP — Full-Feature (Phase 1)

**Filosofia:** Ship everything, iterate fast. O diferencial está no ecossistema completo — entregar parcialmente diluiria a proposta de valor. Sem cortes de funcionalidade.

**Desenvolvimento:** Via agentes de IA. Timeline: 1 semana.

**Todas as 5 jornadas mapeadas suportadas** (Lucas/Iniciante, Carla/Frustrada, Ricardo/Operador, Admin/Sócios, Suporte/Edge Case).

**Capabilities do MVP:**

1. **Plataforma SPA** com autenticação via Hotmart (webhooks compra/cancelamento/vencimento)
2. **Agentes de IA cadastráveis** (ADK + Google Agent Engine): MVP inclui análise técnica, fluxo/volume, estatística histórica, execução inteligente, gestão de risco adaptativa — admin pode cadastrar novos agentes
3. **Modo autônomo** — IA opera, trader observa (dados do bot Nelogica via input manual)
4. **Modo guiado** — "faça isso agora" com explicação e probabilidade histórica
5. **3 mercados:** B3 (ações), índice, cripto
6. **Aprendizado individual adaptativo** — personalização por trader, identificação de padrões de erro
7. **Dashboard de performance** com comparativo vs CDI
8. **Assessment inicial** de nível do trader (iniciante/intermediário/avançado)
9. **Educação integrada** — aulas ao vivo com "Entrar na Sala", gravações, grade da semana, biblioteca de materiais (PDFs, planilhas), vídeos embeddados, conteúdo contextual por nível
10. **Gamificação** — sistema de XP, ranks (Trader → Analista), streaks diários, missões do dia, desafios da semana, leaderboard/ranking semanal
11. **Painel do operador** — input manual de dados Nelogica com validação
12. **Painel admin** — CRUD conteúdo, CRUD agentes de IA (cadastro/configuração), métricas de negócio (MRR, churn, assinantes, engajamento)
13. **Chat de suporte** embeddado
14. **RBAC** — 4 roles (trader, operador, admin, suporte)
15. **Auditoria** — logs imutáveis de todas as recomendações dos agentes
16. **LGPD** — consentimento, retenção, exclusão, portabilidade
17. **Termos de uso** — disclaimer de risco, aceite obrigatório

### Growth (Phase 2)

- Marketplace de agentes financeiros (traders experientes publicam e monetizam agentes)
- Integração direta API Nelogica
- Tiers premium
- A definir com base em dados e feedback do MVP

### Vision (Phase 3)

- Mercados internacionais (Forex, bolsas globais)
- App mobile nativo
- Comunidade e social trading
- Agentes com deep learning avançado
- Expansão América Latina

## User Journeys

### Jornada 1: Lucas — O Iniciante Ambicioso (Trader - Happy Path)

**Cena de Abertura:** Lucas, 28 anos, CLT, vê um anúncio no Instagram sobre multiplicar dinheiro com IA. Nunca operou na bolsa. Paga R$ 299 no Hotmart.

**Ação Crescente:** Recebe email com credenciais. Acessa a plataforma, faz o assessment — classificado como iniciante. Sistema configura modo autônomo. Dashboard limpo com comparativo vs CDI, ecossistema de IAs, e sua jornada (rank Trader, 0 XP). Acessa aulas ao vivo na Capital School e materiais da biblioteca enquanto a IA trabalha. Completa missões do dia e ganha XP.

**Clímax:** Dia 15. Dashboard mostra: carteira +2.3% enquanto CDI está em +0.8%. O agente de execução fez 12 operações que ele jamais teria pensado. "Isso é real."

**Resolução:** Após 30 dias, 1.5x CDI. Nenhuma decisão emocional. Começa a aportar mais capital. De operador estressado, virou investidor tranquilo.

**Requisitos revelados:** Integração Hotmart → provisionamento automático, assessment de nível, modo autônomo, dashboard vs CDI, educação (aulas ao vivo, gravações, biblioteca), gamificação (XP, missões, rank), notificações de resultado.

---

### Jornada 2: Carla — A Trader Frustrada (Recuperação)

**Cena de Abertura:** Carla, 35 anos, já perdeu R$ 15.000 em cursos e operações. Usa TradingView, conhece candlestick, mas o emocional sabota. A um passo de desistir.

**Ação Crescente:** Paga no Hotmart, assessment — intermediária. Modo guiado. O agente diz: "Compre PETR4 a R$ 38.20, stop R$ 37.50, alvo R$ 39.80 — probabilidade histórica 73%". Carla executa.

**Clímax:** Após 3 semanas, o agente de gestão de risco mostra: "Você segura posições perdedoras 40% mais tempo que o recomendado. Ajustamos o stop automaticamente." Carla percebe que o sistema vê o que ela não conseguia ver.

**Resolução:** Em 60 dias, taxa de acerto sobe de 45% para 68%. Confiança recuperada. O sistema corrigiu padrões de erro que anos de curso não resolveram.

**Requisitos revelados:** Modo guiado com recomendações explícitas e probabilidade, gestão de risco adaptativa, identificação de padrões de erro, histórico individual.

---

### Jornada 3: Ricardo — Operador / Especialista em Investimentos

**Cena de Abertura:** Ricardo é o especialista CNPI da equipe. Opera o bot na Nelogica diariamente.

**Ação Crescente:** Mercado abre às 10h. Ricardo executa operações via bot. Ao longo do dia registra resultados — entradas, saídas, ativos, volumes, P&L. Acessa o painel do operador no ai-finance-app.

**Clímax:** Insere resultados na interface. Sistema valida dados (valores, ativos, timestamps). Dados alimentam dashboards de todos os traders e sistema de aprendizado dos agentes.

**Resolução:** Traders veem resultados atualizados. IA usa dados para refinar recomendações. Ciclo diário.

**Requisitos revelados:** Painel de input com formulário, validação de dados, processamento batch, integração com dashboards e sistema de aprendizado.

---

### Jornada 4: Admin — Sócios da Plataforma

**Cena de Abertura:** Alex e sócios gerenciam a plataforma: cadastro de agentes de IA, aulas ao vivo, materiais da biblioteca, monitoramento de métricas e catálogo de produtos.

**Ação Crescente:** Painel admin. Cadastra um novo agente de IA com nome, descrição, capabilities e configurações. Agenda aulas ao vivo na grade da semana. Faz upload de PDFs e planilhas para a biblioteca. Configura exibição por nível de trader. Verifica métricas: assinantes, churn, MRR, engajamento.

**Clímax:** Dashboard mostra churn em 4.8% — perto do limite. Investiga: traders de cripto saindo. Identifica necessidade de ajuste nos agentes de cripto. Ação antes da crise.

**Resolução:** Visibilidade completa + controle de conteúdo = plataforma saudável e responsiva.

**Requisitos revelados:** CRUD agentes de IA, CRUD aulas ao vivo/gravações, CRUD biblioteca (PDFs, planilhas), CRUD cursos/produtos, dashboard de métricas, gestão de conteúdo por nível, alertas de métricas.

---

### Jornada 5: Rafael — Edge Case (Problema e Suporte)

**Cena de Abertura:** Rafael opera no modo guiado. Agente recomenda operação em mini-índice. Executa, mas resultado não aparece no dashboard.

**Ação Crescente:** Chat de suporte embeddado. Descreve problema. Atendente acessa histórico e identifica que o operador ainda não inseriu dados do dia.

**Clímax:** Suporte explica. Dados serão atualizados quando operador completar input diário.

**Resolução:** Dados atualizados, dashboard correto, Rafael segue confiante.

**Requisitos revelados:** Chat de suporte embeddado, acesso ao histórico do usuário, transparência do ciclo de atualização, FAQ/status visível.

---

### Journey Requirements Summary

| Jornada | Capabilities Reveladas |
|---------|----------------------|
| Lucas (Iniciante) | Integração Hotmart, assessment, modo autônomo, dashboard vs CDI, educação (aulas ao vivo, biblioteca), gamificação (XP, missões, rank) |
| Carla (Frustrada) | Modo guiado com probabilidade, gestão de risco adaptativa, identificação de padrões de erro |
| Ricardo (Operador) | Painel de input, validação, processamento batch, integração dashboards + IA |
| Admin (Sócios) | Painel admin, CRUD agentes IA, CRUD aulas/biblioteca, CRUD conteúdo, dashboard métricas, alertas |
| Rafael (Edge Case) | Chat suporte embeddado, histórico do usuário, transparência de atualização |

## Domain-Specific Requirements

### Compliance & Regulatory

- **CNPI (Apimec):** Equipe possui certificação — base legal para emissão de recomendações e relatórios de análise de investimentos
- **CVM:** Posicionamento como analista (CNPI), não consultor de valores mobiliários (CVM 592). Recomendações dos agentes classificadas como relatórios de análise
- **LGPD:** Conformidade obrigatória — dados financeiros sensíveis. Requer: consentimento explícito, política de retenção, direito de exclusão, portabilidade
- **Cripto (BC/CVM):** KYC delegado ao Hotmart. Plataforma faz recomendações apenas — sem custódia de criptoativos
- **Termos de uso:** Disclaimer de riscos, limitação de responsabilidade, aceite obrigatório no onboarding

### Technical Constraints

- **Auditoria:** Todas as recomendações dos agentes logadas com timestamp, input data, decisão, justificativa e resultado. Logs imutáveis desde o MVP
- **Criptografia:** TLS em trânsito, AES-256 em repouso para dados financeiros
- **RBAC:** trader, operador, admin, suporte com permissões estritamente segregadas
- **Disponibilidade:** Operacional durante horário B3 (10h-17h) + 24/7 cripto
- **Retenção de dados:** Política conforme LGPD para histórico de operações, recomendações e dados pessoais

### Integration Requirements

| Integração | Detalhes |
|-----------|----------|
| Hotmart | Webhooks compra/cancelamento/vencimento → provisionamento e revogação. KYC delegado. Validação de assinatura |
| Nelogica | Input manual via operador (MVP). Dados alimentam dashboards e aprendizado dos agentes |
| Google Agent Engine | Deploy agentes ADK. Comunicação segura, timeout handling, circuit breaker |
| Plataforma de aulas ao vivo | Embed de sala ao vivo (streaming) + gravações via iFrame |
| Biblioteca de materiais | Upload/download de PDFs e planilhas — storage próprio |
| Chat de suporte | Widget de terceiro embeddado |

## Functional Requirements

### Onboarding & Autenticação

- FR1: Conta criada automaticamente via webhook de compra do Hotmart
- FR2: Acesso com credenciais recebidas por email
- FR3: Acesso revogado automaticamente via webhook cancelamento/vencimento
- FR4: Aceite obrigatório de termos de uso e disclaimer de risco antes do primeiro acesso
- FR5: Assessment inicial classifica nível (iniciante/intermediário/avançado)
- FR6: Ambiente configurado automaticamente baseado no assessment

### Agentes de IA

- FR7: Plataforma exibe ecossistema de agentes de IA cadastrados, com status (ativo/inativo), descrição e ação principal
- FR8: Análise técnica automatizada de ativos via agente especializado
- FR9: Leitura inteligente de fluxo de ordens e volume via agente especializado
- FR10: Análise de padrões históricos e probabilidades via agente especializado
- FR11: Recomendações otimizadas de entrada e saída via agente de execução
- FR12: Risco ajustado dinamicamente via agente de gestão de risco adaptativa
- FR13: Cada agente opera de forma especializada por tipo de operação e mercado (B3, índice, cripto)
- FR14: Logs de todas as recomendações com timestamp, input data, decisão, justificativa e resultado
- FR15: Feedback do trader sobre qualidade das recomendações

### Modos de Operação

- FR16: Modo autônomo — IA executa, trader observa
- FR17: Modo guiado — IA recomenda ação específica com explicação, trader executa
- FR18: Alternância entre modo autônomo e guiado
- FR19: Recomendações do modo guiado incluem probabilidade histórica de acerto

### Aprendizado Individual Adaptativo

- FR20: Sistema aprende com histórico individual de operações de cada trader
- FR21: Identificação de padrões de erro recorrentes por trader
- FR22: Ajuste personalizado de estratégias de risco baseado em comportamento individual
- FR23: Evolução progressiva das recomendações ao longo do tempo

### Dashboard & Performance

- FR24: Dashboard com comparativo de carteira vs CDI
- FR25: Taxa de acertividade das recomendações dos agentes
- FR26: Histórico de operações e resultados
- FR27: Evolução de nível/rank do trader com barra de progressão e XP
- FR28: Dados em tempo real via WebSocket nas páginas de interação com agentes

### Educação Integrada

- FR29: Trader acessa aulas ao vivo com botão "Entrar na Sala" durante horário programado
- FR30: Trader acessa gravações de aulas anteriores
- FR31: Trader visualiza grade da semana com todas as aulas programadas (categoria, professor, horário, duração)
- FR32: Trader acessa biblioteca de materiais (PDFs, planilhas Excel) para download
- FR33: Admin configura conteúdo educacional por nível do trader (iniciante/intermediário/avançado)
- FR34: Admin cadastra, edita e remove aulas ao vivo (título, professor, categoria, horário, duração)
- FR35: Admin faz upload e gerencia materiais da biblioteca (PDFs, planilhas)

### Gamificação

- FR36: Trader acumula XP ao completar ações na plataforma (usar IAs, assistir aulas, analisar gráficos)
- FR37: Trader progride em ranks (Trader → Analista → níveis superiores) baseado em XP acumulado
- FR38: Trader mantém streak de dias consecutivos de acesso com indicador visual
- FR39: Trader recebe missões diárias com recompensas de XP (ex: "Usar uma IA hoje", "Ver aula", "Analisar gráfico")
- FR40: Trader recebe desafios semanais com recompensas maiores de XP (ex: "Usar 5 IAs diferentes", "7 dias de sequência")
- FR41: Trader visualiza ranking semanal (leaderboard) com posição entre os Top 50 usuários
- FR42: Admin configura missões diárias, desafios semanais e regras de XP

### Input de Dados Operacionais

- FR43: Operador insere resultados do bot Nelogica via formulário dedicado
- FR44: Validação de dados inseridos (valores, ativos, timestamps)
- FR45: Dados integrados nos dashboards de todos os traders
- FR46: Dados alimentam aprendizado dos agentes

### Painel Administrativo

- FR47: Admin cadastra, edita, ativa/desativa e remove agentes de IA na plataforma (nome, descrição, tipo, configurações)
- FR48: Admin gerencia catálogo de cursos e produtos
- FR49: Dashboard de métricas (MRR, churn, assinantes, engajamento, DAU/MAU)
- FR50: Alertas quando métricas atingem limites críticos
- FR51: Visualização e gestão de usuários

### Suporte & Acesso

- FR52: Chat de suporte embeddado
- FR53: Suporte acessa histórico de operações e recomendações do trader
- FR54: Status de atualização de dados visível ao trader
- FR55: RBAC com 4 roles (trader, operador, admin, suporte)
- FR56: Consentimento explícito para coleta de dados (LGPD)
- FR57: Direito de exclusão de dados pessoais (LGPD)
- FR58: Portabilidade de dados (LGPD)
- FR59: Criptografia de dados financeiros em trânsito e em repouso

## Non-Functional Requirements

### Performance

| Requisito | Meta |
|-----------|------|
| First Contentful Paint | < 2s |
| Time to Interactive | < 4s |
| Carregamento dashboard | < 3s |
| WebSocket (real-time) | Latência < 500ms |
| API responses (CRUD, auth) | < 1s |
| Lighthouse score | > 70 |
| Páginas de agentes | Latência variável — indicador de progresso obrigatório |

### Security

- **Criptografia:** TLS 1.3 em trânsito, AES-256 em repouso para dados financeiros
- **Autenticação:** JWT com expiração + refresh token seguro
- **RBAC:** 4 roles com permissões estritamente segregadas
- **Auditoria:** Logs imutáveis de recomendações dos agentes e ações administrativas
- **LGPD:** Consentimento, exclusão, portabilidade, política de retenção
- **Webhooks Hotmart:** Validação de assinatura para prevenir falsificação
- **Proteção:** Rate limiting, CSRF, XSS prevention, SQL injection prevention
- **Isolamento:** Dados financeiros individuais nunca expostos a outros usuários

### Scalability

- **Capacidade inicial:** 10.000 usuários simultâneos (pico abertura mercado 10h)
- **Crescimento:** Arquitetura suporta 10x sem redesign
- **WebSocket:** Milhares de conexões simultâneas nas páginas de agentes
- **Agentes:** Google Agent Engine gerencia escalabilidade — plataforma suporta chamadas concorrentes
- **Banco de dados:** Projetado para crescimento de dados de operações e histórico individual

### Reliability

- **Uptime:** 99.9% (~8.7h downtime/ano máximo)
- **Zero data loss:** Replicação e backup obrigatórios
- **Redundância:** Failover automático, health checks, sistema não pode cair
- **Backup:** Contínuo/incremental com point-in-time recovery
- **Degradação graciosa:** Agente indisponível não afeta os demais; dashboard nunca fica inacessível
- **Monitoramento:** Alertas automáticos para degradação, erros e indisponibilidade

### Accessibility & Responsiveness

- **WCAG 2.1 nível A:** Contraste mínimo, navegação por teclado, labels em formulários, alt text
- **Desktop:** Experiência primária (dashboards, gráficos, agentes)
- **Tablet:** Funcional, layout adaptado
- **Mobile browser:** Desejável — experiência simplificada para acompanhamento

### Web App Architecture

- **SPA:** Framework frontend moderno, navegação sem reload
- **Real-time:** WebSocket/SSE apenas nas páginas de interação com agentes
- **Browser:** Chrome (últimas 2 versões) como target primário
- **Autenticação:** JWT/session com provisionamento via webhook Hotmart
- **State management:** Gerenciamento complexo (dados de mercado, estado dos agentes, perfil do trader)
- **Embeds:** iFrame para vídeos, widget de terceiro para chat de suporte

## Risk Analysis

### Technical Risks

| Risco | Prob. | Impacto | Mitigação |
|-------|-------|---------|-----------|
| Scope vs timeline (1 semana para MVP completo) | Alta | Alto | Desenvolvimento com agentes de IA acelera drasticamente. Priorizar features críticas se necessário |
| 5 agentes de IA com qualidade no dia 1 | Média | Alto | ADK + Google Agent Engine como stack confiável. Começar pelos mais simples, iterar |
| Aprendizado individual sem dados no lançamento | Alta | Médio | Performance inicial mais genérica, melhora com uso |
| Integração Hotmart (3 webhooks) | Baixa | Alto | Webhooks padrão Hotmart, bem documentados. Retry automático + monitoramento |
| Dados do operador incorretos | Média | Alto | Validação rigorosa no input, revisão antes de publicação, rollback |
| Indisponibilidade durante pregão | Baixa | Alto | SLA 99.9%, monitoramento, alertas, failover automático |

### Regulatory Risks

| Risco | Impacto | Mitigação |
|-------|---------|-----------|
| Agente recomenda operação com perda significativa | Perda financeira + reputacional | Disclaimer nos termos, gestão de risco com limites, logs auditáveis |
| Violação LGPD | Multa até 2% faturamento | Consentimento explícito, DPO designado, política retenção/exclusão |
| Questionamento regulatório CVM | Risco de enquadramento como consultoria | Posicionamento como análise (CNPI), termos de uso, parecer jurídico preventivo |

### Market & Innovation Risks

| Risco | Mitigação |
|-------|-----------|
| Produto completo sem validação de mercado | Marketing agressivo pós-lançamento, feedback loop rápido, iteração baseada em dados |
| Acertividade agentes < 70% | Modo guiado como safety net — trader mantém controle enquanto agentes evoluem |
| Aprendizado individual não converge | Aceitar como limitação do MVP, monitorar e iterar |
| Resistência da comunidade trading | Posicionamento intencional — produto para quem quer resultado, não para quem gosta de operar |
| Mercado copia o modelo | First-mover advantage + dados individuais acumulados = moat crescente |

### Resource Risks

| Risco | Mitigação |
|-------|-----------|
| Desenvolvimento solo com agentes de IA | v1 pode ter rough edges. Funcionalidade core > polish. Iterar rápido |
| Sem suporte dedicado no dia 1 | FAQ + atendimento manual pelos sócios inicialmente |
