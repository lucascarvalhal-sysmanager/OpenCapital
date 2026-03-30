---
stepsCompleted: [step-01-init, step-02-discovery, step-02b-vision, step-02c-executive-summary, step-03-success, step-04-journeys, step-05-domain, step-06-innovation, step-07-project-type, step-08-scoping, step-09-functional, step-10-nonfunctional, step-11-polish, step-e-01-discovery, step-e-02-review, step-e-03-edit]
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
  billing: Pagar.me (checkout proprio) - modulo independente em subdominio, Orders API, webhooks order.paid/order.canceled/charge.refunded. Stripe mantido como codigo morto para uso futuro
  database: Firebase (Firestore)
  auth: Firebase Auth
lastEdited: '2026-03-27'
editHistory:
  - date: '2026-03-27'
    changes: 'Migracao Stripe → Pagar.me como gateway ativo. Stripe mantido como codigo morto. FR83/FR84 atualizados (Orders API, webhooks order.paid/order.canceled/charge.refunded, HMAC-SHA256). Integration Requirements: Stripe deprecated, Pagar.me adicionado. Adapter pattern via config. FR1/FR3/FR63 atualizados. Security/Risk atualizados'
  - date: '2026-03-26'
    changes: 'Seguranca e Sessao: FR88-FR95 (2FA login, device management, sessao longa, gate assinatura, SendGrid). Migracao ActiveCampaign → SendGrid. Integration Requirements atualizado. Security expandido. MVP Capabilities 17-18 adicionadas'
  - date: '2026-03-24'
    changes: 'Migracao Hotmart → Stripe checkout proprio. Hotmart deprecated. Novo dominio funcional: Checkout & Billing (FR80-FR87). Modulo independente em subdominio. Catalogo de produtos no admin. FR1/FR3/FR63/FR73 atualizados. Integration Requirements: Hotmart removido, Stripe adicionado. Security/Risk/Compliance atualizados'
  - date: '2026-03-17'
    changes: 'Página Institucional pública (FR71-FR73) inspirada em Investing.com com integração Klarifeed. FAQ público (FR74-FR76) com conteúdo MD versionado, 9 categorias, URLs individuais para tracking. SEO atualizado para páginas públicas. Klarifeed SEO (FR77-FR78): artigos públicos indexáveis, meta tags dinâmicas, structured data NewsArticle, sitemap XML dinâmico. FR61 redefinido: leitura pública, agente exclusivo assinantes'
  - date: '2026-03-15'
    changes: 'Pluggy Open Finance: FR65-FR70 substituem FR39-FR42 (Nelogica cancelada). Epic 6 cancelado. Integration Requirements atualizado (Nelogica → Pluggy). Dados reais de carteira via Open Finance alimentam dashboard e desbloqueiam correlação Klarifeed'
  - date: '2026-03-11'
    changes: 'Adição do Klarifeed (FR55-FR62) e integração ActiveCampaign (FR63-FR64). Klarifeed: MVP capability 16, jornadas Lucas/Carla, Integration Requirements (coleção news), NFRs de performance, correlação carteira-notícia, agente conversacional inline. ActiveCampaign: email boas-vindas com credenciais no webhook Hotmart + reset de senha custom. Integration Requirements atualizado'
  - date: '2026-03-05'
    changes: 'Educação redefinida: Panda Video (API) para vídeos gravados + Zoom para aulas ao vivo. Atualização de FR25-FR31, Integration Requirements, MVP Capabilities, journeys e Web App Architecture'
  - date: '2026-03-03'
    changes: 'Desacoplamento de agentes (consumo vs construção), migração Firebase (Auth + Firestore), remoção Redis, épicos 4/5 movidos para Phase 2'
---

# Product Requirements Document - ai-finance-app

**Author:** Alex
**Date:** 2026-03-02

## Executive Summary

O ai-finance-app é uma plataforma web B2C de inteligência artificial para o mercado financeiro brasileiro que transforma traders em investidores. O produto resolve uma falha estrutural do mercado: plataformas de trading oferecem ferramentas sem orientação, cursos ensinam teoria sem suporte na execução, e bots automatizam entradas sem otimizar saídas. O resultado é um ciclo de perda e desistência que afeta massivamente quem entra na bolsa.

A plataforma consome agentes de IA especializados expostos por APIs dedicadas em Cloud Run e operados por um time externo. No MVP, a plataforma entrega a infraestrutura completa de consumo: registry de agentes com metadata de runtime, interface de interação para modos conversacional e action, logs de auditoria e feedback — pronta para operar conforme os agentes forem disponibilizados. Educação integrada via vídeos gravados (Panda Video), aulas ao vivo (Zoom) e biblioteca de materiais (PDFs, planilhas). Klarifeed — feed de notícias financeiras geradas por IA a partir de fontes oficiais, curadas e condensadas para consumo na plataforma, com correlação à carteira do usuário. Gamificação com XP, ranks, streaks, missões e leaderboard impulsiona engajamento. Mercados suportados: B3 (ações), índice e cripto.

Modelo B2C com assinatura via checkout proprio (Pagar.me) em subdominio dedicado. Catalogo de produtos gerenciado no admin. Metas: 10.000 usuários no 2º trimestre, R$ 5M MRR, churn 3-5%, performance da carteira recomendada 1.5x CDI.

### O Diferencial

O diferencial não é a automação — é o **resultado que surpreende**. Os agentes entregam análises e execuções que o trader sozinho não pensaria, com resultados acima do esperado. Enquanto concorrentes tratam IA como ferramenta auxiliar (alertas, indicadores), o ai-finance-app posiciona a IA como **operador principal**. O trader deixa de operar e passa a investir — seu dia a dia se resume a observar ganhos e aportar mais capital.

Nenhuma solução conhecida no mercado brasileiro ou global combina educação embeddada + agentes de IA autônomos + operação automatizada em uma única plataforma comercial B2C para traders. É a primeira plataforma comercial que posiciona agentes de IA como funcionalidade core para operação financeira. Os agentes são desenvolvidos por um time dedicado e consumidos pela plataforma via facade backend, a partir de runtimes externos.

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
| Billing | Pagar.me (checkout proprio) — modulo independente em subdominio, Orders API, webhooks order.paid/order.canceled/charge.refunded. Stripe mantido como codigo morto |
| Stack de IA | APIs de agentes em Cloud Run consumidas via backend facade (agentes desenvolvidos por time separado) |
| Banco de dados | Firebase (Firestore) |
| Autenticação | Firebase Auth |
| Dados operacionais | Input manual de resultados do bot Nelogica via operador |
| Timeline | 1 semana (desenvolvimento via agentes de IA) |
| SEO | Aplicável para páginas públicas: institucional (`/`), FAQ (`/faq`), notícias Klarifeed (futuro). Produto logado não indexado |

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

- **Infraestrutura de agentes:** Registry, interface de interação, auditoria e feedback prontos para consumo dos agentes quando entregues pelo time dedicado
- **Acertividade dos agentes:** >= 70% (dependência externa — time de agentes)
- **Feedback loop:** Sistema de feedback integrado para medir qualidade percebida dos agentes
- **Disponibilidade:** 99.9% uptime — B3 (10h-17h) + 24/7 cripto
- **Pagar.me:** Webhooks processados com < 1min de latencia para provisionamento. Checkout disponivel com uptime 99.9%
- **Input Nelogica:** Interface de operador funcional com validação de dados
- **Firebase:** Auth e Firestore operacionais com security rules configuradas

### Measurable Outcomes

| Outcome | Meta | Timeframe | Medição |
|---------|------|-----------|---------|
| Lucratividade vs CDI | 1.5x CDI | 30 dias | Dashboard de carteira |
| Acertividade agentes | >= 70% | Contínuo | Tracking de recomendações |
| Usuários ativos | 10.000 | 2º trimestre | Base de assinantes |
| MRR | R$ 5M | Acelerado | Pagar.me Dashboard + admin analytics |
| Churn | 3-5% | Mensal | Cancelamentos / base |
| NPS | > 50 | Trimestral | Pesquisa in-app |
| DAU/MAU | > 40% | Contínuo | Analytics de uso |

## Product Scope & Phased Development

### MVP — Plataforma + Infraestrutura de Agentes (Phase 1)

**Filosofia:** Entregar a plataforma completa com toda a infraestrutura pronta para consumo dos agentes. Os agentes de IA são desenvolvidos por um time dedicado em paralelo e publicados como runtimes externos. A plataforma foca em: autenticação, educação, gamificação, operação, administração e a camada de consumo/registry de agentes.

**Desenvolvimento:** Via agentes de IA. Timeline: 1 semana.

**Capabilities do MVP:**

1. **Plataforma SPA** com autenticacao via Firebase Auth + provisionamento via checkout proprio com Pagar.me (pagamento/cancelamento/reembolso)
2. **Registry de agentes de IA** — cadastro, visualização e gerenciamento de agentes consumidos pela plataforma. Admin cadastra informações dos agentes (nome, descrição, tipo, mercados, status, metadata de runtime, configurações e modo de interação). Agentes desenvolvidos por time separado
3. **Infraestrutura de runtime de agentes** — camada de integração backend pronta (circuit breaker, timeout, retry, logs, contrato canônico) para consumir agentes expostos por APIs externas em Cloud Run
4. **3 mercados suportados:** B3 (ações), índice, cripto (estrutura de dados pronta)
5. **Dashboard de performance** com comparativo vs CDI
6. **Assessment inicial** de nível do trader (iniciante/intermediário/avançado)
7. **Educação integrada** — vídeos gravados via Panda Video (API) organizados por assuntos/categorias, aulas ao vivo via Zoom (link/embed), grade da semana, biblioteca de materiais (PDFs, planilhas), conteúdo filtrado por nível
8. **Gamificação** — sistema de XP, ranks (Trader → Analista), streaks diários, missões do dia, desafios da semana, leaderboard/ranking semanal
9. **Painel do operador** — input manual de dados Nelogica com validação
10. **Painel admin** — CRUD conteúdo, CRUD registry de agentes de IA, métricas de negócio (MRR, churn, assinantes, engajamento)
11. **Chat de suporte** embeddado
12. **RBAC** — 4 roles (trader, operador, admin, suporte)
13. **Auditoria** — infraestrutura de logs imutáveis pronta para recomendações dos agentes
14. **LGPD** — consentimento, retenção, exclusão, portabilidade
15. **Termos de uso** — disclaimer de risco, aceite obrigatório
16. **Klarifeed** — feed de notícias financeiras geradas por IA a partir de fontes oficiais, curadas e regeradas para a plataforma. Dashboard exibe 1 notícia de capa + 3 chamadas correlacionadas à carteira do usuário. Área dedicada com editorial completo do dia e paginação. Referências das fontes sempre visíveis. Like para validação de qualidade. Dados na coleção `news` do Firestore. Rota: `/news/:macrotheme/:year/:month/:day/:slugname`. Referência UX: Perplexity Discover. Fase futura: exposição pública e interação via agente de IA
17. **Seguranca avancada** — 2FA por email/WhatsApp no login (codigo 5 digitos via SendGrid), limite de 2 dispositivos por conta com fingerprinting e email de aviso, sessao longa com persistencia local
18. **Billing gate** — acesso a plataforma condicionado a assinatura ativa, pagina de renovacao integrada ao checkout proprio

### Growth (Phase 2)

- **Agentes de IA operacionais** — agentes entregues pelo time dedicado, consumidos pela plataforma
- **Modo autônomo** — IA opera, trader observa (requer agentes operacionais)
- **Modo guiado** — "faça isso agora" com explicação e probabilidade histórica (requer agentes operacionais)
- **Aprendizado individual adaptativo** — personalização por trader, identificação de padrões de erro (requer agentes + histórico)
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

**Cena de Abertura:** Lucas, 28 anos, CLT, vê um anúncio no Instagram sobre multiplicar dinheiro com IA. Nunca operou na bolsa. Acessa checkout.theopencapital.com.br, escolhe o produto, preenche cadastro e paga via Pagar.me (Pix, cartao a vista ou parcelado).

**Ação Crescente:** Recebe email com credenciais. Acessa a plataforma, faz o assessment — classificado como iniciante. Dashboard limpo com comparativo vs CDI, ecossistema de IAs (registry com agentes cadastrados), e sua jornada (rank Trader, 0 XP). No dashboard, a seção Klarifeed exibe uma notícia de capa e 3 chamadas correlacionadas aos ativos da sua carteira — Lucas descobre que a IA não só opera, mas também o mantém informado sobre o que impacta seus investimentos. Acessa aulas ao vivo via Zoom e vídeos gravados na biblioteca Panda Video. Explora materiais de apoio (PDFs, planilhas). Completa missões do dia e ganha XP.

**Clímax:** Dia 15. Dashboard mostra resultados das operações registradas pelo operador: carteira +2.3% enquanto CDI está em +0.8%. Uma notícia no Klarifeed explica o cenário macro por trás do resultado. "Isso é real — e eu entendo o porquê."

**Resolução:** Após 30 dias, 1.5x CDI. Começa a aportar mais capital. De operador estressado, virou investidor tranquilo e informado. Quando agentes de IA estiverem operacionais (Phase 2), a experiência será ainda mais autônoma.

**Requisitos revelados:** Checkout proprio (Pagar.me) → provisionamento automatico, assessment de nivel, dashboard vs CDI, Klarifeed (noticias correlacionadas a carteira), educacao (aulas ao vivo, gravacoes, biblioteca), gamificacao (XP, missoes, rank), registry de agentes.

---

### Jornada 2: Carla — A Trader Frustrada (Recuperação)

**Cena de Abertura:** Carla, 35 anos, já perdeu R$ 15.000 em cursos e operações. Usa TradingView, conhece candlestick, mas o emocional sabota. A um passo de desistir. Acessa o checkout, faz cadastro e paga via Pagar.me.

**Ação Crescente:** Assessment — intermediária. Acessa a plataforma, explora o ecossistema de agentes e os materiais educacionais. Acompanha o dashboard com os resultados do operador. Navega até o Klarifeed e encontra um editorial sobre demissões em uma fintech — algo que impacta diretamente um ativo que ela acompanhava. Dá like na notícia. Engaja com gamificação e aulas ao vivo.

**Clímax:** Com a educação integrada, o Klarifeed trazendo contexto macro sobre seus ativos e o acompanhamento via dashboard, Carla começa a entender seus erros e o mercado de forma mais ampla. Quando os agentes estiverem operacionais (Phase 2), o modo guiado e a gestão de risco adaptativa potencializarão sua recuperação.

**Resolução:** A plataforma oferece educação, informação contextualizada e visibilidade desde o dia 1. Com os agentes (Phase 2), a experiência completa — modo guiado, identificação de padrões de erro, ajuste de risco — transformará sua operação.

**Requisitos revelados:** Dashboard de performance, Klarifeed (notícias contextualizadas, like), educação integrada, gamificação. Phase 2: modo guiado com recomendações e probabilidade, gestão de risco adaptativa, identificação de padrões de erro.

---

### Jornada 3: Ricardo — Operador / Especialista em Investimentos

**Cena de Abertura:** Ricardo é o especialista CNPI da equipe. Opera o bot na Nelogica diariamente.

**Ação Crescente:** Mercado abre às 10h. Ricardo executa operações via bot. Ao longo do dia registra resultados — entradas, saídas, ativos, volumes, P&L. Acessa o painel do operador no ai-finance-app.

**Clímax:** Insere resultados na interface. Sistema valida dados (valores, ativos, timestamps). Dados alimentam dashboards de todos os traders.

**Resolução:** Traders veem resultados atualizados. Dados ficam disponíveis para consumo futuro pelos agentes (Phase 2). Ciclo diário.

**Requisitos revelados:** Painel de input com formulário, validação de dados, processamento batch, integração com dashboards.

---

### Jornada 4: Admin — Sócios da Plataforma

**Cena de Abertura:** Alex e sócios gerenciam a plataforma: cadastro de agentes de IA, aulas ao vivo, materiais da biblioteca, monitoramento de métricas e catálogo de produtos.

**Ação Crescente:** Painel admin. Cadastra informações de um novo agente de IA no registry (nome, descrição, tipo, mercados, configurações, endpoint de runtime, modo de interação, modo de resultado) — o agente em si é mantido pelo time de agentes. Agenda aulas ao vivo via Zoom na grade da semana. Gerencia vídeos gravados via Panda Video API (categorias, assuntos). Faz upload de PDFs e planilhas para a biblioteca. Configura exibição por nível de trader. Verifica métricas: assinantes, churn, MRR, engajamento.

**Clímax:** Dashboard mostra churn em 4.8% — perto do limite. Investiga: traders de cripto saindo. Ação antes da crise.

**Resolução:** Visibilidade completa + controle de conteúdo = plataforma saudável e responsiva.

**Requisitos revelados:** CRUD registry de agentes de IA, CRUD aulas ao vivo/gravações, CRUD biblioteca (PDFs, planilhas), CRUD cursos/produtos, dashboard de métricas, gestão de conteúdo por nível, alertas de métricas.

---

### Jornada 5: Rafael — Edge Case (Problema e Suporte)

**Cena de Abertura:** Rafael acompanha seus resultados no dashboard. Nota que uma operação registrada pelo operador não aparece nos dados.

**Ação Crescente:** Chat de suporte embeddado. Descreve problema. Atendente acessa histórico e identifica que o operador ainda não inseriu dados do dia.

**Clímax:** Suporte explica. Dados serão atualizados quando operador completar input diário.

**Resolução:** Dados atualizados, dashboard correto, Rafael segue confiante.

**Requisitos revelados:** Chat de suporte embeddado, acesso ao histórico do usuário, transparência do ciclo de atualização, FAQ/status visível.

---

### Journey Requirements Summary

| Jornada | Capabilities Reveladas |
|---------|----------------------|
| Lucas (Iniciante) | Checkout Pagar.me, assessment, dashboard vs CDI, Klarifeed (noticias correlacionadas a carteira), educacao (aulas ao vivo, biblioteca), gamificacao (XP, missoes, rank), registry de agentes |
| Carla (Frustrada) | Dashboard de performance, Klarifeed (notícias contextualizadas, like), educação integrada, gamificação. Phase 2: modo guiado, gestão de risco adaptativa, padrões de erro |
| Ricardo (Operador) | Painel de input, validação, processamento batch, integração dashboards |
| Admin (Sócios) | Painel admin, CRUD registry agentes IA, CRUD aulas/biblioteca, CRUD conteúdo, dashboard métricas, alertas |
| Rafael (Edge Case) | Chat suporte embeddado, histórico do usuário, transparência de atualização |

## Domain-Specific Requirements

### Compliance & Regulatory

- **CNPI (Apimec):** Equipe possui certificação — base legal para emissão de recomendações e relatórios de análise de investimentos
- **CVM:** Posicionamento como analista (CNPI), não consultor de valores mobiliários (CVM 592). Recomendações dos agentes classificadas como relatórios de análise
- **LGPD:** Conformidade obrigatória — dados financeiros sensíveis. Requer: consentimento explícito, política de retenção, direito de exclusão, portabilidade
- **Cripto (BC/CVM):** KYC proprio via formulario de cadastro (CPF, dados pessoais). Plataforma faz recomendacoes apenas — sem custodia de criptoativos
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
| ~~Hotmart~~ | ~~DEPRECATED — substituido por checkout proprio. Sprint Change Proposal 2026-03-24~~ |
| ~~Stripe~~ | ~~DEPRECATED — codigo mantido como morto para uso futuro. Substituido por Pagar.me como gateway ativo~~ |
| Pagar.me | Gateway ativo. Checkout transparente via Orders API. Pix (a vista), Credito a vista com desconto, Parcelado ate 12x. Webhooks: order.paid, order.canceled, charge.refunded. Validacao de assinatura HMAC-SHA256. Adapter pattern permite trocar provider via config |
| Pluggy (Open Finance) | Conexão com instituições financeiras brasileiras via Open Finance. Widget Pluggy Connect para autenticação. API para investimentos (posições, saldos, tipos) e transações (aplicações, resgates). Sync diário via Cloud Run scheduler + sync manual sob demanda. Substitui input manual Nelogica |
| APIs de agentes em Cloud Run | Consumo de agentes provisionados por time externo. Comunicação segura via backend facade, timeout handling, retry, circuit breaker e normalização de contrato |
| Firebase Auth | Autenticacao de usuarios, custom claims para RBAC, provisionamento via checkout Pagar.me |
| Firebase Firestore | Banco de dados principal. Security rules para isolamento de dados por usuário |
| Panda Video | API para vídeos gravados — listagem, organização por categorias, embed do player |
| Zoom | Aulas ao vivo — link/embed de sala, sem streaming próprio |
| Biblioteca de materiais | Upload/download de PDFs e planilhas — storage próprio |
| Klarifeed (coleção `news`) | Notícias financeiras geradas por IA já armazenadas no Firestore. Campos: title, slug, macrotheme, theme, paragraphs (com referências por parágrafo), thumbnail, status, published_at, year, month, day. Leitura pela plataforma |
| ~~ActiveCampaign~~ | ~~DEPRECATED — substituido por SendGrid. Sprint Change Proposal 2026-03-25~~ |
| SendGrid | Emails transacionais via API v3 com Dynamic Templates. 6 tipos: boas-vindas, reset senha, confirmacao pagamento, codigo login 2FA, aviso dispositivo novo. WhatsApp Messaging API como fallback para codigo de login |
| Chat de suporte | Widget de terceiro embeddado |

## Functional Requirements

### Onboarding & Autenticação

- FR1: Conta criada durante o fluxo de checkout proprio (registro + pagamento via Pagar.me)
- FR2: Acesso com credenciais recebidas por email
- FR3: Acesso revogado via webhook Pagar.me charge.refunded ou acao administrativa. Expiracao automatica por subscription_expires_at
- FR4: Aceite obrigatório de termos de uso e disclaimer de risco antes do primeiro acesso
- FR5: Assessment inicial classifica nível (iniciante/intermediário/avançado)
- FR6: Ambiente configurado automaticamente baseado no assessment
- FR63: Email de boas-vindas enviado via SendGrid com credenciais de acesso apos confirmacao de pagamento via Pagar.me (webhook order.paid)
- FR64: Reset de senha via flow custom — usuario solicita, backend gera link seguro e dispara email via SendGrid. Nao utiliza o flow nativo do Firebase Auth

### Registry e Infraestrutura de Agentes de IA

- FR7: Plataforma exibe registry de agentes de IA cadastrados, com status (ativo/inativo), descrição, tipo e mercados suportados
- FR8: Admin cadastra, edita, ativa/desativa e remove informações de agentes no registry (nome, descrição, tipo, mercados, configurações, metadata de runtime e modo de interação)
- FR9: Infraestrutura de execução de agentes pronta (timeout, retry, circuit breaker, logs, contrato canônico) para consumo dos agentes quando disponibilizados
- FR10: Logs de todas as recomendações com timestamp, input data, decisão, justificativa e resultado (infraestrutura pronta para quando agentes operarem)
- FR11: Feedback do trader sobre qualidade das recomendações (infraestrutura pronta)

### Modos de Operação (Phase 2 — requer agentes operacionais)

- FR12: Modo autônomo — IA executa, trader observa
- FR13: Modo guiado — IA recomenda ação específica com explicação, trader executa
- FR14: Alternância entre modo autônomo e guiado
- FR15: Recomendações do modo guiado incluem probabilidade histórica de acerto

### Aprendizado Individual Adaptativo (Phase 2 — requer agentes + histórico)

- FR16: Sistema aprende com histórico individual de operações de cada trader
- FR17: Identificação de padrões de erro recorrentes por trader
- FR18: Ajuste personalizado de estratégias de risco baseado em comportamento individual
- FR19: Evolução progressiva das recomendações ao longo do tempo

### Dashboard & Performance

- FR20: Dashboard com comparativo de carteira vs CDI
- FR21: Taxa de acertividade das recomendações dos agentes (dados disponíveis quando agentes operarem)
- FR22: Histórico de operações e resultados
- FR23: Evolução de nível/rank do trader com barra de progressão e XP
- FR24: Dados em tempo real ou request/response nas páginas de interação com agentes, conforme metadata do agente

### Educação Integrada

- FR25: Trader acessa aulas ao vivo via Zoom (link/embed) durante horário programado
- FR26: Trader acessa vídeos gravados via Panda Video, organizados por assuntos e categorias
- FR27: Trader visualiza grade da semana com todas as aulas ao vivo programadas (categoria, professor, horário, duração)
- FR28: Trader acessa biblioteca de materiais (PDFs, planilhas Excel) para download
- FR29: Admin configura conteúdo educacional por nível do trader (iniciante/intermediário/avançado)
- FR30: Admin cadastra, edita e remove aulas ao vivo (Zoom) e gerencia vídeos gravados (Panda Video API) — título, professor, categoria, horário, duração
- FR31: Admin faz upload e gerencia materiais da biblioteca (PDFs, planilhas)

### Gamificação

- FR32: Trader acumula XP ao completar ações na plataforma (assistir aulas, explorar agentes, analisar gráficos)
- FR33: Trader progride em ranks (Trader → Analista → níveis superiores) baseado em XP acumulado
- FR34: Trader mantém streak de dias consecutivos de acesso com indicador visual
- FR35: Trader recebe missões diárias com recompensas de XP (ex: "Ver aula", "Explorar agente", "Analisar gráfico")
- FR36: Trader recebe desafios semanais com recompensas maiores de XP (ex: "7 dias de sequência", "Explorar 3 agentes")
- FR37: Trader visualiza ranking semanal (leaderboard) com posição entre os Top 50 usuários
- FR38: Admin configura missões diárias, desafios semanais e regras de XP

### ~~Input de Dados Operacionais~~ (CANCELADO — substituído por Pluggy Open Finance)

- ~~FR39: Operador insere resultados do bot Nelogica via formulário dedicado~~ → Substituído por FR65
- ~~FR40: Validação de dados inseridos (valores, ativos, timestamps)~~ → Substituído por FR66
- ~~FR41: Dados integrados nos dashboards de todos os traders~~ → Substituído por FR67
- ~~FR42: Dados disponíveis para consumo futuro pelos agentes (Phase 2)~~ → Substituído por FR70

### Pluggy Open Finance — Conexão de Investimentos

- FR65: Trader conecta suas contas de investimento via Pluggy Connect Widget (bancos e corretoras brasileiras via Open Finance)
- FR66: Trader pode conectar múltiplas instituições financeiras simultaneamente
- FR67: Dados de investimentos (posições, saldos, tipos, subtipos) e transações (aplicações, resgates) são sincronizados da Pluggy e exibidos no dashboard
- FR68: Sync diário automático via Cloud Run scheduler atualiza posições e transações de todos os itens conectados
- FR69: Trader pode solicitar sync manual ("atualizar agora") sob demanda
- FR70: Dados de investimentos disponíveis para consumo pelos agentes e correlação com Klarifeed (FR57, FR60)

### Painel Administrativo

- FR43: Admin gerencia catálogo de cursos e produtos
- FR44: Dashboard de métricas (MRR, churn, assinantes, engajamento, DAU/MAU)
- FR45: Alertas quando métricas atingem limites críticos
- FR46: Visualização e gestão de usuários

### Klarifeed — Notícias Financeiras por IA

- FR55: Klarifeed exibe artigos financeiros gerados por IA a partir de fontes oficiais, curados e condensados, com referências (fonte, logo, link original) sempre visíveis em todos os contextos
- FR56: Página de artigo individual acessível via `/news/:macrotheme/:year/:month/:day/:slugname` com título, parágrafos, referências por parágrafo, thumbnail e fontes originais
- FR57: Dashboard exibe seção Klarifeed com 1 notícia de capa (destaque) + 3 chamadas em colunas, correlacionadas com os ativos da carteira do usuário via macrotheme/theme
- FR58: Página dedicada Klarifeed exibe todas as notícias do dia em formato editorial, com paginação para navegação do histórico
- FR59: Trader pode dar like em notícias como validação de qualidade do conteúdo gerado
- FR60: Lógica de correlação carteira-notícia cruza macrotheme/theme das notícias com os setores/ativos da carteira do usuário para priorizar exibição no dashboard
- FR61: Klarifeed: artigos públicos acessíveis sem login para leitura. Agente conversacional exclusivo para assinantes (modal de cadastro para visitantes)
- FR77: Páginas de artigo Klarifeed otimizadas para SEO: SSR/SSG, meta tags dinâmicas (title, description, og:image com thumbnail), structured data schema.org NewsArticle para rich snippets
- FR78: Sitemap XML dinâmico incluindo artigos publicados do Klarifeed, atualizado automaticamente
- FR79: Trader ou visitante pode compartilhar artigos do Klarifeed via link copiável, WhatsApp, X (Twitter) e LinkedIn. URL compartilhada é a URL pública do artigo (SEO-friendly)
- FR62: Página de artigo individual exibe agente conversacional inline (estilo Perplexity "Ask follow-up") que responde perguntas sobre a notícia e assuntos correlacionados. Agente recebe state com perfil do usuário (nome, experiência, tolerância a risco, perfil de investimento) + conteúdo da notícia. Conversa efêmera. Agente cadastrado no registry (Epic 5) mas só ativa na página do artigo — no dashboard, click redireciona para `/news`. Em contexto público (visitante não autenticado), o campo de pergunta é exibido mas ao interagir abre modal de cadastro/login em vez de acionar o agente

### Página Institucional (Pública)

- FR71: Página institucional pública (sem login) acessível na raiz (`/`) com foco em credibilidade e informação sobre a plataforma. Inspirada no Investing.com
- FR72: Página institucional integra notícias recentes do Klarifeed como vitrine de conteúdo gerado por IA, exibindo artigos públicos selecionados
- FR73: Pagina institucional inclui secoes informacionais sobre a plataforma, mercados suportados, diferenciais e CTA para checkout proprio (checkout.theopencapital.com.br)

### FAQ (Público)

- FR74: FAQ público acessível em `/faq` com categorias navegáveis, cada categoria com URL própria (`/faq/:slug`) para tracking
- FR75: Conteúdo do FAQ armazenado em arquivos Markdown versionados no repositório, renderizados no frontend
- FR76: FAQ organizado em 9 categorias: Cancelamento e Reembolso, Pagamento e Cobrança, Meu Plano, Primeiros Passos, Programa de Indicação, Quem Somos, Área do Assinante, Dados e Segurança, Privacidade e LGPD

### Checkout & Billing (Modulo Independente)

- FR80: Vitrine publica de produtos em subdominio dedicado (`checkout.theopencapital.com.br`) com listagem de produtos ativos, imagem, titulo, preco e detalhes
- FR81: Fluxo de checkout em 3 etapas: cadastro (`/[product-slug]/cadastro`), pagamento (`/[product-slug]/pagamento`), confirmacao (`/[product-slug]/confirmacao`)
- FR82: Registro de usuario no checkout com: nome, email, senha, CPF, telefone, data de nascimento, endereco completo, aceite de termos
- FR83: Pagamento via Pagar.me com suporte a Pix (a vista), cartao de credito a vista com desconto, e parcelado ate 12x. Adapter pattern permite trocar provider via config (Pagar.me ativo, Stripe como codigo morto)
- FR84: Webhooks Pagar.me: order.paid (provisiona acesso), order.canceled (marca cancelamento), charge.refunded (revoga acesso) com idempotencia. Validacao HMAC-SHA256
- FR85: Catalogo de produtos no Firestore com CRUD administrativo: nome, slug, descricao, imagem, precos, formas de pagamento, status
- FR86: Checkout busca dados do produto dinamicamente do catalogo (preco nao hardcoded)
- FR87: Order tracking — pedido criado com status pending, atualizado para paid/failed/refunded via webhook

### Seguranca e Sessao

- FR88: Login requer codigo de verificacao de 5 digitos enviado por email (SendGrid). Codigo expira em 10 minutos. Max 3 tentativas por codigo
- FR89: Fallback de codigo de verificacao via WhatsApp (SendGrid Messaging API). Ativavel pelo usuario
- FR90: Maximo 2 dispositivos autorizados por conta. Dispositivos excedentes sao bloqueados no login
- FR91: Email de aviso ao usuario quando novo dispositivo e registrado na conta
- FR92: Sessao permanece ativa pelo maximo tempo possivel (Firebase Auth persistence LOCAL com refresh token ~1 ano)
- FR93: Usuario sem assinatura ativa e redirecionado obrigatoriamente para pagina de renovacao. Plataforma inacessivel sem subscription ativa
- FR94: Pagina de renovacao de assinatura exibe produto(s) disponivel(is) com CTA para checkout proprio

### Emails Transacionais (SendGrid)

- FR95: Emails transacionais enviados via SendGrid com dynamic templates: boas-vindas, reset de senha, confirmacao de pagamento, codigo de login, aviso de dispositivo novo

### Suporte & Acesso

- FR47: Chat de suporte embeddado
- FR48: Suporte acessa histórico de operações e recomendações do trader
- FR49: Status de atualização de dados visível ao trader
- FR50: RBAC com 4 roles (trader, operador, admin, suporte) via Firebase Auth custom claims
- FR51: Consentimento explícito para coleta de dados (LGPD)
- FR52: Direito de exclusão de dados pessoais (LGPD)
- FR53: Portabilidade de dados (LGPD)
- FR54: Criptografia de dados financeiros em trânsito e em repouso

## Non-Functional Requirements

### Performance

| Requisito | Meta |
|-----------|------|
| First Contentful Paint | < 2s |
| Time to Interactive | < 4s |
| Carregamento dashboard | < 3s |
| Streaming sob demanda (real-time) | Latência < 500ms quando aplicável |
| API responses (CRUD, auth) | < 1s |
| Lighthouse score | > 70 |
| Páginas de agentes | Latência variável — indicador de progresso obrigatório |
| Klarifeed — listagem | < 2s para carregamento inicial, paginação com cursor para volume alto |
| Klarifeed — artigo individual | < 1.5s para renderização completa |

### Security

- **Criptografia:** TLS 1.3 em trânsito, AES-256 em repouso para dados financeiros
- **Autenticação:** Firebase Auth com tokens gerenciados e custom claims para RBAC
- **RBAC:** 4 roles com permissões estritamente segregadas
- **Auditoria:** Logs imutáveis de recomendações dos agentes e ações administrativas
- **LGPD:** Consentimento, exclusão, portabilidade, política de retenção
- **Webhooks Pagar.me:** Validacao de assinatura HMAC-SHA256 para prevenir falsificacao. Stripe mantido como codigo morto
- **2FA Login:** Codigo de verificacao de 5 digitos por email (SendGrid) + fallback WhatsApp. Obrigatorio em todo login
- **Device Management:** Max 2 dispositivos por conta. Fingerprinting via User-Agent + device_id cookie. Email de aviso em novo dispositivo
- **Sessao:** Firebase Auth persistence LOCAL. Refresh token ~1 ano. Revogavel pelo backend
- **Subscription Gate:** Plataforma inacessivel sem assinatura ativa. Defense in depth (frontend middleware + backend validation)
- **Proteção:** Rate limiting, CSRF, XSS prevention, validação de input
- **Isolamento:** Dados financeiros individuais nunca expostos a outros usuários

### Scalability

- **Capacidade inicial:** 10.000 usuários simultâneos (pico abertura mercado 10h)
- **Crescimento:** Arquitetura suporta 10x sem redesign
- **Streaming:** Conexões simultâneas apenas para agentes que exigem streaming; agentes action usam request/response
- **Agentes:** Runtimes externos em Cloud Run gerenciam escalabilidade dos agentes; plataforma suporta chamadas concorrentes via facade backend
- **Banco de dados:** Firestore com design de coleções otimizado para crescimento de dados de operações e histórico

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
- **Real-time:** Streaming opcional apenas nas páginas de interação com agentes que o exigirem
- **Browser:** Chrome (últimas 2 versões) como target primário
- **Autenticacao:** Firebase Auth com provisionamento via checkout Pagar.me e custom claims para RBAC
- **State management:** Gerenciamento complexo (dados de mercado, estado dos agentes, perfil do trader)
- **Embeds:** Panda Video player (vídeos gravados), Zoom (aulas ao vivo), widget de terceiro para chat de suporte

## Risk Analysis

### Technical Risks

| Risco | Prob. | Impacto | Mitigação |
|-------|-------|---------|-----------|
| Scope vs timeline (1 semana para MVP plataforma) | Alta | Alto | Escopo focado em plataforma + infraestrutura de agentes. Desenvolvimento com agentes de IA acelera drasticamente |
| Dependência do time de agentes para entrega | Alta | Alto | Plataforma funciona sem agentes (educação, gamificação, dashboard). Agentes são incrementais |
| Integração Firebase (Auth + Firestore) | Baixa | Médio | Firebase é stack madura com SDKs oficiais para Python e JS. Documentação extensa |
| Integracao Pagar.me (checkout + webhooks) | Baixa | Alto | Pagar.me API v5 madura, SDK Python oficial. Webhook retry automatico. Checkout transparente (formulario proprio, sem iframe). Adapter pattern permite fallback para Stripe |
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
| Acertividade agentes < 70% (Phase 2) | Plataforma entrega valor via educação e dashboard independente dos agentes. Modo guiado como safety net quando agentes operarem |
| Agentes atrasam entrega | Plataforma é funcional sem agentes — educação, gamificação, dashboard e operador operam independentemente |
| Resistência da comunidade trading | Posicionamento intencional — produto para quem quer resultado, não para quem gosta de operar |
| Mercado copia o modelo | First-mover advantage + dados individuais acumulados = moat crescente |

### Resource Risks

| Risco | Mitigação |
|-------|-----------|
| Desenvolvimento solo com agentes de IA | v1 pode ter rough edges. Funcionalidade core > polish. Iterar rápido |
| Sem suporte dedicado no dia 1 | FAQ + atendimento manual pelos sócios inicialmente |
