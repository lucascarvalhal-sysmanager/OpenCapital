---
stepsCompleted: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
status: complete
inputDocuments: [product-brief-ai-finance-app-2026-03-02.md, prd.md]
lastEdited: '2026-03-05'
editHistory:
  - date: '2026-03-05'
    changes: 'Removidas referências a modos autônomo/guiado (Phase 2 no PRD). Educação ajustada: Capital School → Educação com Panda Video (vídeos gravados) + Zoom (aulas ao vivo) + biblioteca de materiais, alinhado com PRD.'
---

# UX Design Specification ai-finance-app

**Author:** Alex
**Date:** 2026-03-03

---

<!-- UX design content will be appended sequentially through collaborative workflow steps -->

## Executive Summary

### Project Vision

O ai-finance-app é uma plataforma web SaaS B2C que transforma a experiência de investir no mercado financeiro brasileiro. Através de agentes de IA especializados, a plataforma assume a complexidade operacional — análise técnica, leitura de fluxo, gestão de risco — permitindo que o usuário evolua de "trader estressado" para "investidor tranquilo". O produto oferece aprendizado individual adaptativo, educação integrada (vídeos gravados via Panda Video, aulas ao vivo via Zoom, biblioteca de materiais) e gamificação.

Do ponto de vista de UX, o desafio central é: tornar inteligência artificial sofisticada acessível para qualquer pessoa, independente do nível técnico, em um contexto onde dinheiro real está em jogo e emoções são intensas. A experiência deve transmitir controle, tranquilidade, empolgação e profissionalismo.

### Target Users

**Perfis primários (traders):**

- **Lucas (Iniciante):** Nunca operou na bolsa. Nível técnico variável (de jovens digitais a pessoas com dificuldade tecnológica). Precisa de simplicidade extrema e educação integrada. Usa principalmente mobile para acompanhar e desktop quando quer explorar.
- **Carla (Frustrada):** Já perdeu dinheiro. Conhece o básico do mercado. Precisa recuperar confiança com identificação de seus padrões de erro. Experiência híbrida desktop/mobile.
- **Rafael (Inconsistente):** Sabe operar mas sem consistência. Precisa de gestão de risco adaptativa e estatísticas personalizadas. Mais orientado a desktop para análise profunda.

**Perfis operacionais:**

- **Ricardo (Operador CNPI):** Input diário de dados do bot Nelogica. Precisa de formulários eficientes com validação.
- **Admin (Sócios):** Gestão de agentes de IA, conteúdo educacional, métricas de negócio. Desktop exclusivo.

**Contexto de uso:** Acesso em momentos específicos do dia (abertura de mercado, fechamento, análise noturna). Mobile para acompanhamento rápido de resultados, desktop para operação completa e análise. Todos os níveis de habilidade técnica devem ser suportados.

### Key Design Challenges

1. **Design adaptativo por nível:** Interface que não intimida iniciantes nem subestima traders experientes. O assessment inicial configura o ambiente, mas a experiência deve ser fluida para qualquer perfil.
2. **Experiência híbrida desktop/mobile:** Coerência visual e funcional entre dispositivos, com mobile otimizado para acompanhamento rápido e desktop para operação completa.
3. **Simplicidade na complexidade:** Agentes de IA, gamificação, educação — tudo deve parecer um ecossistema coeso, não uma coleção de funcionalidades. Informação progressiva, não sobrecarga.
4. **Equilíbrio emocional em contexto financeiro:** Transmitir controle e tranquilidade com dinheiro real em jogo. Celebrar resultados positivos sem parecer cassino. Comunicar perdas com transparência sem gerar pânico.

### Design Opportunities

1. **Onboarding como momento mágico:** Assessment + configuração automática por perfil pode criar experiência personalizada desde o primeiro acesso, diferenciando-se de concorrentes genéricos.
2. **Gamificação como diferencial competitivo:** XP, ranks, missões e leaderboard em contexto financeiro — raro no mercado, potencial de aumentar engagement e retenção drasticamente.
3. **IA como narrativa, não como dados:** Contar a história do que os agentes fizeram pelo trader, transformando métricas em contexto emocional e resultados compreensíveis.

## Core User Experience

### Defining Experience

O ai-finance-app funciona como um hub diário onde o trader transita entre três pólos de valor: observar resultados (dashboard de performance), interagir com agentes de IA (motor principal do produto) e aprender (educação integrada). Não existe uma única ação dominante — o valor está no ecossistema integrado.

A interação com os agentes de IA é o ponto central que deve ser absolutamente sem fricção. É através dos agentes que o trader recebe análises, recomendações e execuções que ele não conseguiria sozinho. Se essa interação falhar, todo o ecossistema perde valor.

O momento definidor de sucesso é o retorno financeiro real. É quando o trader vê resultado positivo que toda a proposta de valor se confirma. O design deve construir uma ponte direta entre "usar a plataforma" e "perceber retorno".

### Platform Strategy

| Aspecto | Decisão |
|---------|---------|
| Tipo | Web responsiva (SPA) |
| Desktop | Experiência completa — operação, análise, admin |
| Mobile browser | Acompanhamento rápido — resultados, notificações, consulta |
| Offline | Não necessário — 100% online |
| Capacidades nativas | Não utiliza — experiência web pura |
| Input primário | Desktop: mouse/teclado · Mobile: touch |
| Browser target | Chrome (últimas 2 versões) como primário |

### Effortless Interactions

- **Interação com agentes:** Conversar com qualquer agente de IA deve ser tão natural quanto enviar uma mensagem. Zero configuração, zero barreiras técnicas.
- **Visualização de resultados:** Ao abrir a plataforma, o trader vê imediatamente como está performando — resultado do dia, comparativo vs CDI, ações dos agentes.
- **Navegação entre pólos:** Transitar de dashboard → agentes → educação → gamificação sem atrito, com contexto preservado.
- **Ajustes automáticos:** Gestão de risco, personalização de recomendações e evolução do perfil acontecem sem intervenção do trader.
- **Onboarding express:** Do primeiro acesso ao primeiro contato com a IA em poucos cliques. Assessment rápido, configuração automática, agente disponível imediatamente.

### Critical Success Moments

1. **Primeiro contato com a IA (Dia 1):** Trader interage com um agente pela primeira vez e recebe uma análise que surpreende pela qualidade. "Isso é diferente de tudo que já vi."
2. **Primeiro retorno financeiro (Dias 1-30):** O momento decisivo — trader vê lucro real gerado com auxílio da IA. Valida a assinatura e constrói confiança definitiva.
3. **Reconhecimento de padrão (Semanas 2-4):** Sistema identifica um padrão de erro do trader e ajusta automaticamente. "O sistema me conhece."
4. **Consistência percebida (Mês 2+):** Trader percebe que resultados estão estáveis e crescentes. De trader estressado para investidor tranquilo.

**Momento de risco crítico:** Se a interação com os agentes tiver fricção (lento, confuso, resultado incompreensível), o trader desiste antes de chegar ao retorno financeiro. A experiência com os agentes é o gatekeeper de toda a retenção.

### Experience Principles

1. **IA sem fricção:** Interagir com os agentes deve ser a coisa mais fácil da plataforma. Zero barreiras entre o trader e a inteligência artificial.
2. **Resultado visível primeiro:** O retorno financeiro é o que mantém o usuário. Sempre destacar resultados, progresso e impacto da IA de forma clara e imediata.
3. **Hub, não ferramenta:** A experiência é um ecossistema coeso (agentes + dashboard + educação + gamificação), não uma coleção de funcionalidades isoladas. Navegação fluida entre os pólos.
4. **Confiança progressiva:** O design constrói confiança incrementalmente — do primeiro acesso ao primeiro lucro, cada interação reforça que o sistema funciona.

## Desired Emotional Response

### Primary Emotional Goals

O ai-finance-app deve provocar uma combinação de duas percepções emocionais complementares:

1. **Surpresa com resultados:** "Eu não faço nada e estou ganhando dinheiro" — a IA entrega resultados que o trader não conseguiria sozinho. Empolgação genuína.
2. **Confiança profissional:** "Isso é sério e confiável" — a plataforma transmite solidez, transparência e competência. Não é brinquedo, não é aposta.

A fusão dessas duas percepções é o diferencial emocional: um produto que surpreende com resultados enquanto mantém seriedade e controle. O trader sente que está no lugar certo.

### Emotional Journey Mapping

| Momento | Emoção Desejada | Intensidade |
|---------|----------------|-------------|
| Primeiro acesso | Curiosidade + impressão de profissionalismo | Média |
| Assessment + configuração | Personalização → "foi feito pra mim" | Média-alta |
| Primeiro contato com agente | Surpresa → "essa análise é melhor do que eu faria" | Alta |
| Dia a dia operacional | Tranquilidade + controle → "está tudo rodando" | Baixa-média |
| Dinheiro entrando | Empolgação + celebração — momento de deleite principal | Alta |
| Dia de perda | Calma + compreensão → "faz parte do processo" | Baixa |
| Subida de rank / missão completa | Pertencimento + progresso | Média-alta |
| Retorno diário à plataforma | Hábito positivo → "quero ver como está hoje" | Média |

### Micro-Emotions

**Emoções a cultivar (todas igualmente importantes):**

- **Confiança > Ceticismo:** O trader precisa acreditar que a IA funciona. Transparência em dados, acertividade visível e logs acessíveis constroem essa confiança.
- **Empolgação > Ansiedade:** Resultados positivos celebrados, perdas comunicadas com naturalidade estatística. O trader se anima sem ficar ansioso.
- **Pertencimento > Isolamento:** Gamificação cria senso de comunidade — o trader evolui junto com outros, mesmo sem social features explícitas.

**Emoções a evitar ativamente:**

- Pânico ou alarme em dias de perda financeira
- Sensação de cassino, aposta ou jogo de azar
- Confusão ou sobrecarga diante da complexidade dos agentes
- Desconfiança por falta de transparência nos resultados ou decisões da IA

### Design Implications

| Emoção Desejada | Decisão de Design |
|-----------------|-------------------|
| Confiança | Dados transparentes, logs acessíveis, linguagem técnica-mas-acessível, indicadores de acertividade visíveis |
| Tranquilidade | Paleta sóbria, espaçamento generoso, informação progressiva sem sobrecarga |
| Empolgação (dinheiro entrando) | Animações de celebração no resultado positivo — momento "wow" principal. Efeito visual diferenciado quando lucro é registrado |
| Controle | Dashboard como tela inicial, status dos agentes sempre visível, nível do trader claro |
| Pertencimento | Leaderboard visível, rank com progressão, streaks diários, missões compartilhadas |
| Calma em perdas | Linguagem neutra e contextualizada ("resultado do dia: -0.3%, dentro do esperado"), sem cores alarmantes |
| Profissionalismo | Tipografia limpa, grid consistente, tom institucional, sem excessos visuais |

### Emotional Design Principles

1. **Celebrar dinheiro, não ação:** O momento "wow" é o resultado financeiro, não a interação com a interface. Animações e destaque para quando lucro entra.
2. **Perdas são estatística, não drama:** Dias negativos comunicados como parte natural do processo, com contexto estatístico. Sem vermelho alarmante, sem notificações de pânico.
3. **Transparência gera confiança:** Mostrar o que a IA fez, por que fez, e qual foi o resultado. Logs e acertividade acessíveis reforçam credibilidade.
4. **Progresso é social:** Gamificação conecta o trader a uma jornada coletiva. Leaderboard, ranks e missões criam pertencimento mesmo sem chat ou comunidade.

## UX Pattern Analysis & Inspiration

### Inspiring Products Analysis

**Nubank — Simplicidade Fintech**
- Onboarding fluido com mínimo de etapas
- Linguagem acessível para assuntos financeiros complexos
- Dashboard limpo com KPI principal em destaque (saldo/rendimento)
- Transições suaves entre funcionalidades
- Tom profissional e acessível — confiança sem frieza
- **Lição para o ai-finance-app:** Referência de como apresentar dados financeiros de forma simples e gerar confiança com design clean

**TradingView — Ferramentas de Mercado**
- Gráficos responsivos e interativos com performance excepcional
- Customização poderosa sem complexidade aparente
- Real-time sem travamentos como prioridade de engenharia
- Comunidade integrada ao produto (ideas, scripts, social)
- **Lição para o ai-finance-app:** Referência de como entregar ferramentas de mercado com performance impecável e dados em tempo real

**Binance — Ecossistema Cripto**
- Hub unificado com múltiplas funcionalidades
- Modos simples e avançado — mesma plataforma, duas experiências
- Dashboard adaptativo por nível do usuário
- Gamificação leve integrada (missões, recompensas, tasks)
- Disponibilidade e performance 24/7
- **Lição para o ai-finance-app:** Referência de hub com múltiplas funcionalidades e adaptação por nível

**XP/Rico — Plataforma de Investimentos BR**
- Educação integrada diretamente à plataforma de investimentos
- Conteúdo segmentado por nível de experiência
- Dashboard de carteira com comparativos e benchmarks
- Assessment de perfil no onboarding
- **Lição para o ai-finance-app:** Referência de como integrar educação à operação e segmentar por nível — valida assessment + conteúdo contextual

**iFood/Uber — UX de Massa**
- Simplicidade extrema — qualquer pessoa consegue usar
- Feedback imediato e visual para cada ação
- Status em tempo real sempre visível e claro
- Funciona perfeitamente em qualquer dispositivo
- **Lição para o ai-finance-app:** Referência de acessibilidade universal — se o Lucas (iniciante) consegue pedir comida, deve conseguir usar a plataforma

### Transferable UX Patterns

**Padrões de Navegação:**
- **Hub unificado (Binance):** Múltiplas funcionalidades acessíveis de um dashboard central → aplica-se aos três pólos (agentes, dashboard, educação)
- **Modo simples/avançado (Binance):** Duas experiências na mesma plataforma → aplica-se à adaptação por nível do assessment

**Padrões de Interação:**
- **Feedback imediato (iFood/Uber):** Cada ação gera resposta visual instantânea → crítico para interação com agentes de IA (indicador de progresso, resposta parcial)
- **Status em tempo real (Uber):** Estado do sistema sempre visível → aplica-se ao status dos agentes e resultados operacionais
- **Onboarding express (Nubank):** Mínimo de etapas para começar a usar → do assessment ao primeiro agente em poucos cliques

**Padrões Visuais:**
- **Dashboard limpo com KPI em destaque (Nubank):** Informação principal primeiro, detalhes sob demanda → dashboard de performance com resultado vs CDI em destaque
- **Gráficos responsivos (TradingView):** Performance visual sem travamentos → dados de mercado e performance fluidos
- **Gamificação integrada (Binance):** Missões e recompensas sem poluir a experiência principal → XP, ranks e streaks como camada complementar

### Anti-Patterns to Avoid

1. **Travamento e lentidão:** Principal irritação citada. Apps que não respondem rapidamente destroem confiança — especialmente em contexto financeiro onde segundos importam. Performance é requisito zero.
2. **Sobrecarga de informação no primeiro acesso:** Plataformas financeiras que jogam dezenas de gráficos e indicadores na tela inicial afastam iniciantes. Informação progressiva, não tudo de uma vez.
3. **Jargão técnico sem contexto:** Usar termos como "stop loss", "take profit", "hedge" sem explicação exclui o Lucas (iniciante). Linguagem acessível com tooltip para termos técnicos.
4. **Gamificação invasiva:** Popups de missões, badges e notificações que interrompem o fluxo principal. Gamificação deve ser uma camada opcional, nunca uma barreira.
5. **Feedback ausente em ações da IA:** Agente processando sem indicador visual = usuário acha que travou. Sempre mostrar progresso e status.

### Design Inspiration Strategy

**Adotar diretamente:**
- Dashboard clean com KPI principal (resultado vs CDI) em destaque (Nubank)
- Feedback imediato e indicadores de progresso em toda interação (iFood/Uber)
- Assessment de perfil no onboarding com configuração automática (XP/Rico)
- Status em tempo real dos agentes sempre visível (Uber)

**Adaptar para o contexto:**
- Modo simples/avançado da Binance → adaptar como experiência visual diferenciada por nível do assessment
- Gamificação da Binance → adaptar com XP, ranks e missões integrados ao contexto financeiro/educacional, sem invasividade
- Educação da XP/Rico → adaptar com vídeos gravados (Panda Video) + aulas ao vivo (Zoom) + biblioteca de materiais, organizados por nível e categoria

**Evitar completamente:**
- Interfaces que travam ou não respondem — performance como prioridade de engenharia desde o dia 1
- Complexidade visual de plataformas como MetaTrader — excesso de painéis, indicadores e configurações na tela inicial
- Onboarding extenso com dezenas de etapas — máximo 3-4 passos até o primeiro contato com a IA

## Design System Foundation

### Design System Choice

**shadcn/ui + Tailwind CSS** como fundação do design system do ai-finance-app.

shadcn/ui é uma coleção de componentes reutilizáveis construídos com Radix UI e Tailwind CSS. Diferente de bibliotecas tradicionais, os componentes são copiados para o projeto (não instalados como dependência), oferecendo controle total sobre customização e comportamento.

### Rationale for Selection

| Critério | Avaliação |
|----------|-----------|
| Velocidade de desenvolvimento | Alta — componentes prontos, copy-paste, sem config complexa |
| Customização | Total — cada componente é seu, ajustável sem limitações |
| Profissionalismo visual | Alto — design sóbrio e moderno, ideal para fintech |
| Compatibilidade com IA | Excelente — agentes de IA geram código shadcn/ui com alta qualidade |
| Ecossistema | Rico — charts, tables, forms, dialogs, sheets, comandos |
| Acessibilidade | Built-in via Radix UI primitives (WCAG 2.1 nível A) |
| Dark mode | Suporte nativo via Tailwind CSS |
| Performance | Leve — sem runtime CSS-in-JS, Tailwind compila para CSS mínimo |
| Manutenção | Baixa — componentes são código seu, sem breaking changes de lib |

### Implementation Approach

- **Framework:** React/Next.js (compatibilidade nativa com shadcn/ui)
- **Styling:** Tailwind CSS com design tokens customizados
- **Componentes base:** shadcn/ui como ponto de partida para todos os elementos UI
- **Componentes custom:** Construir sobre shadcn/ui para necessidades específicas (cards de agentes, dashboard financeiro, gamificação)
- **Iconografia:** Lucide Icons (padrão do shadcn/ui)
- **Charts:** Recharts via shadcn/ui charts ou Tremor para dashboards financeiros
- **Responsividade:** Tailwind breakpoints (mobile-first)

### Customization Strategy

**Design Tokens a definir:**
- Paleta de cores (sóbria, profissional, com acentos para celebração de resultados)
- Tipografia (limpa, legível em números/dados financeiros)
- Espaçamento (generoso — transmitir tranquilidade)
- Bordas e sombras (sutis — profissionalismo sem peso)
- Animações (celebração para lucro, suaves para transições)

**Componentes custom necessários:**
- Card de agente de IA (status, ação, interação)
- Dashboard de performance financeira (gráficos, KPIs, comparativo CDI)
- Interface de chat/interação com agentes
- Cards de gamificação (XP, rank, streak, missões)
- Grade de aulas ao vivo (Zoom) e player de vídeo gravado (Panda Video embed)
- Formulário de input operacional (Nelogica)

**Temas:**
- Tema claro como padrão (profissionalismo, clareza)
- Dark mode disponível (preferência comum em plataformas financeiras)

## Defining Core Experience

### Defining Experience

**"A IA trabalha por você enquanto você observa seu dinheiro crescer."**

O trader não opera — ele investe. Abre a plataforma, vê que os agentes fizeram operações inteligentes, e percebe o resultado financeiro positivo. É assim que descreveria para um amigo: "Eu tenho uma IA que opera pra mim e eu só acompanho os ganhos."

A experiência definidora não é uma ação específica do usuário, mas a percepção de que um time de agentes inteligentes está trabalhando por ele. O trader é o investidor estratégico, não o operador estressado.

### User Mental Model

**Modelo mental:** "Tenho assistentes inteligentes que trabalham pra mim. Meu trabalho é acompanhar, aprender e aportar mais capital."

**Referência mental:** Ter um assessor de investimentos particular — mas automatizado, transparente e acessível por R$ 299/mês.

**Transição mental desejada:**
- De: "Preciso analisar, decidir e executar" (trader)
- Para: "Preciso observar, confiar e aportar" (investidor)

**Soluções atuais e suas limitações:**
- TradingView para análise + Profit/MetaTrader para execução + cursos para aprender — tudo separado, manual, sem inteligência integrada
- O ai-finance-app unifica tudo com IA como protagonista: análise automática, execução inteligente, educação contextual — em um único hub

### Success Criteria

| Critério | Indicador de Sucesso |
|----------|---------------------|
| "Isso funciona" | Trader vê resultado positivo nos primeiros 30 dias |
| "É fácil" | Interação com agentes sem atrito — tanto proativa quanto conversacional |
| "Estou no controle" | Resumo narrativo claro do que aconteceu e por quê |
| "É rápido" | Dashboard carrega < 3s, agentes respondem com feedback imediato |
| "Confio na IA" | Probabilidades históricas e logs acessíveis em toda recomendação |
| "Quero voltar" | Hábito diário de abrir → ver resumo → interagir se quiser → fechar tranquilo |

### Novel UX Patterns

**Abordagem: Combinação inovadora de padrões familiares**

Nenhum padrão isolado é novo — a inovação está na combinação no contexto de IA financeira:

- **Chat conversacional** (familiar de WhatsApp/ChatGPT) → interação com agentes
- **Dashboard financeiro** (familiar de Nubank/XP) → performance e resultados
- **Cards de insight/feed** (familiar de redes sociais) → resumo narrativo e recomendações
- **Status em tempo real** (familiar de Uber) → estado dos agentes

**Padrão genuinamente novo:** O resumo narrativo na abertura da plataforma. Em vez de dados brutos, o sistema conta a história do que a IA fez pelo trader. Esse padrão educa o usuário sobre o funcionamento do sistema organicamente.

**Metáfora principal:** Time de assistentes especializados trabalhando 24/7 para o trader. Cada agente é um "especialista" com nome, função e status visível.

### Experience Mechanics

**1. Iniciação — Abrir a Plataforma (Tela Inicial):**
- Resumo narrativo: "Seus agentes realizaram 8 operações hoje. Resultado: +R$ 420 (+1.2%). Destaque: Agente de Execução identificou oportunidade em PETR4 com 78% de probabilidade."
- Ecossistema de IAs disponíveis com status visual (ativo/processando/aguardando)
- Recomendação de trade ativa com dados de entrada, alvo e probabilidade
- Performance geral (resultado vs CDI) como contexto visual

**2. Interação com Agentes — Dois Modos Coexistentes:**

**Modo Proativo (seleção → análise automática):**
- Trader seleciona ativo, mercado ou tema
- Agente entrega análise automaticamente em cards de insight
- Inclui gráficos, probabilidades, recomendação de ação
- Fluxo: selecionar → aguardar (com indicador) → receber análise

**Modo Conversacional (pergunta → resposta):**
- Trader faz pergunta em linguagem natural
- Agente responde como ChatGPT especializado em mercado financeiro
- Suporta follow-ups e contexto da conversa
- Fluxo: digitar → aguardar (com streaming) → ler resposta → perguntar mais

**3. Feedback — Indicadores de Confiança:**
- Cada recomendação exibe probabilidade histórica de acerto
- Status visual do agente: pensando → analisando dados → resposta pronta
- Resultado das operações atualizado com animação de celebração quando lucro entra
- Acertividade acumulada do agente visível (ex: "78% de acerto nos últimos 30 dias")

**4. Ciclo Contínuo — Sem "Fim" Definido:**
- O trader não tem tarefa a completar — o loop é contínuo
- Sucesso = abrir o dashboard e ver positivo
- Ciclo diário: abrir → ver resumo narrativo → interagir se quiser → fechar tranquilo
- Gamificação (XP, missões) cria micro-ciclos de engajamento dentro do loop principal

## Visual Design Foundation

### Color System

**Nota:** Paleta de cores específica será definida pelo time de design/branding. Este documento estabelece a semântica e função das cores, não os valores exatos.

**Cores Semânticas (funções obrigatórias):**

| Função | Uso | Nota |
|--------|-----|------|
| Primary | Ações principais, navegação ativa, CTAs | Deve transmitir confiança e profissionalismo |
| Secondary | Ações secundárias, elementos complementares | Suporte à cor primária |
| Success | Lucro, resultado positivo, operação bem-sucedida | Cor de celebração — momento "wow" |
| Warning | Alertas, métricas próximas do limite | Atenção sem alarme |
| Error/Loss | Perdas, erros, falhas | Comunicar sem pânico — tom neutro, não alarmante |
| Neutral | Textos, bordas, backgrounds, cards | Base da interface |
| AI/Agent | Identificação visual dos agentes de IA | Diferenciação clara de elementos de IA vs. dados estáticos |

**Princípios cromáticos:**
- Perdas financeiras NÃO devem usar vermelho alarmante — usar tom neutro/suave (alinhado com princípio emocional "perdas são estatística, não drama")
- Lucros devem ter cor vibrante e celebratória (alinhado com momento "wow")
- Elementos de IA devem ter identidade visual distinta do restante da interface
- Contraste mínimo WCAG 2.1 AA (4.5:1 para texto, 3:1 para elementos grandes)
- Dark mode como variante disponível (preferência comum em plataformas financeiras)

### Typography System

**Nota:** Fontes específicas serão definidas pelo time de design/branding. Este documento estabelece a escala e hierarquia tipográfica.

**Requisitos da fonte escolhida:**
- Excelente legibilidade em números e dados financeiros (tabular numbers)
- Suporte completo a caracteres especiais (R$, %, acentos pt-BR)
- Pesos disponíveis: Regular (400), Medium (500), Semibold (600), Bold (700)
- Boa renderização em telas de baixa resolução (variável user base)

**Escala Tipográfica (base 16px):**

| Nível | Tamanho | Peso | Uso |
|-------|---------|------|-----|
| Display | 2.25rem (36px) | Bold | Resultado financeiro principal, número em destaque |
| H1 | 1.875rem (30px) | Semibold | Título de página |
| H2 | 1.5rem (24px) | Semibold | Título de seção |
| H3 | 1.25rem (20px) | Medium | Subtítulo, card title |
| Body Large | 1.125rem (18px) | Regular | Resumo narrativo, textos de destaque |
| Body | 1rem (16px) | Regular | Texto padrão, descrições |
| Body Small | 0.875rem (14px) | Regular | Labels, metadata, texto secundário |
| Caption | 0.75rem (12px) | Regular | Timestamps, disclaimers, notas de rodapé |

**Números financeiros:**
- Usar font-variant-numeric: tabular-nums para alinhamento em tabelas
- Valores monetários em destaque: Display ou H2 com peso Bold
- Percentuais e variações: Body Large com cor semântica (success/loss)

### Spacing & Layout Foundation

**Sistema de Espaçamento (base 4px):**

| Token | Valor | Uso |
|-------|-------|-----|
| space-1 | 4px | Espaçamento mínimo entre ícone e label |
| space-2 | 8px | Padding interno compacto, gap entre itens inline |
| space-3 | 12px | Padding interno padrão de badges e chips |
| space-4 | 16px | Padding de cards, gap entre elementos relacionados |
| space-6 | 24px | Separação entre seções dentro de um card |
| space-8 | 32px | Separação entre cards, margem lateral mobile |
| space-10 | 40px | Separação entre seções da página |
| space-12 | 48px | Margem lateral desktop, separação entre blocos |
| space-16 | 64px | Espaçamento entre seções principais da página |

**Princípio:** Espaçamento generoso — transmitir tranquilidade, não sobrecarga. Preferir mais espaço branco a densidade de informação.

**Grid System:**

| Contexto | Estrutura |
|----------|-----------|
| Desktop (≥1280px) | 12 colunas, gutter 24px, max-width 1440px |
| Tablet (768-1279px) | 8 colunas, gutter 16px |
| Mobile (< 768px) | 4 colunas, gutter 16px, padding lateral 16px |

**Layout da Aplicação (Desktop) — Conforme protótipo Base44:**
- Header fixo superior: logo + identificação da área + dark mode toggle + avatar
- Boas-vindas personalizada abaixo do header
- Layout 2 colunas: conteúdo principal (~65%) + sidebar de jornada/gamificação (~35%)
- Sem sidebar lateral de navegação — navegação via tabs contextuais
- Scroll vertical na área de conteúdo principal

**Layout da Aplicação (Mobile):**
- Header compacto com logo e avatar
- Conteúdo full-width com scroll vertical (coluna principal primeiro)
- Jornada/gamificação empilhada abaixo do conteúdo principal
- Bottom navigation bar para seções principais
- Cards empilhados verticalmente

### Accessibility Considerations

**WCAG 2.1 Nível A (requisito mínimo do PRD):**
- Contraste mínimo 4.5:1 para texto normal, 3:1 para texto grande
- Navegação completa por teclado (tab, enter, escape, setas)
- Labels em todos os campos de formulário
- Alt text em imagens e gráficos informativos
- Focus indicators visíveis em todos os elementos interativos
- Hierarquia de headings semântica (h1 > h2 > h3)

**Considerações específicas para fintech:**
- Números financeiros com tamanho mínimo Body (16px) — nunca Caption
- Gráficos com legendas textuais acessíveis (não apenas cor)
- Status dos agentes comunicado por ícone + texto (não apenas cor)
- Animações de celebração respeitam prefers-reduced-motion

## Design Direction Decision

### Design Directions Explored

A direção de design foi definida a partir de protótipo funcional existente construído no Base44 (app.base44.com). O protótipo estabelece layout, hierarquia de informação, padrões de navegação, estrutura de cards e sistema de gamificação como referência definitiva para implementação.

**Referência visual:** 4 screenshots do protótipo Base44 disponíveis em `/docs/`

### Chosen Direction

**Direção: Layout do protótipo Base44 como referência definitiva.**

**Estrutura Global (Desktop):**
- Header fixo superior: Logo "FinanceAI" + "ÁREA DO ALUNO" + dark mode toggle + avatar
- Boas-vindas personalizada com nome, status do plano e streak
- Layout principal em 2 colunas: conteúdo (~65%) + sidebar de jornada/gamificação (~35%)
- Sem sidebar lateral de navegação — navegação via tabs contextuais no conteúdo
- Tema dark como padrão

**Tela Principal — Dashboard do Trader:**

Coluna esquerda (~65%):
- Saudação personalizada: "Bem-vindo de volta, {nome}" + status (Online, Plano, streak)
- Seção "ECOSSISTEMA DE IAS" com contagem de ferramentas disponíveis
- Grid de cards de agentes (2 colunas) — cada card contém:
  - Ícone identificador do agente
  - Nome do agente + subtítulo descritivo em cor de destaque
  - Parágrafo de descrição
  - Lista de capabilities (bullet points)
  - CTA de ação principal (link)
  - Badge de status (ATIVO)
- Seção "EDUCAÇÃO" com cards de aulas ao vivo (Zoom) e vídeos gravados (Panda Video)

Coluna direita (~35%) — "SUA JORNADA":
- Rank atual com barra de progressão (Trader → Analista) + XP total
- Sequência ativa (streak) com calendário semanal visual e checks diários
- Ranking da Semana (Top 50) — leaderboard com posição, nome, rank, XP
  - Destaque visual para "Você" na lista
  - Mensagem motivacional: "Você está em #4 — ganhe mais XP para subir!"
- Desafios da Semana com progresso e recompensa XP
- Missões do Dia com checklist, progresso (ex: 1/4) e XP por missão
  - Missões concluídas com strikethrough visual

**Tela de Educação:**
- Tabs de navegação: Início | Cursos | Gravações
- Card de aula ao vivo em destaque:
  - Badge "AO VIVO AGORA" (vermelho) + categoria (TRADING)
  - Título, professor, dia, horário
  - Descrição da aula
  - Botão "Entrar na Sala" + duração
- Grade da Semana com cards por dia:
  - Badge de categoria colorido (Trading, Macro, Renda Fixa, Análise, Cripto, Mentalidade)
  - Badge "AO VIVO" quando aplicável
  - Professor, dia, horário, duração
  - Link "Ver calendário →"
- Sidebar Biblioteca:
  - Lista de materiais (PDFs, Excel) com ícone por tipo
  - Nome do material + tipo (PDF/EXCEL)
  - Link "Ver todos os materiais →"

### Agentes de IA

**Nota:** Os agentes no protótipo (News IA, Chart IA, Closing IA, Portfolio IA, CopyTrade IA, SURIA) são exemplos ilustrativos. Os agentes reais serão cadastráveis via painel admin (FR47 do PRD).

**Padrão de card de agente (definitivo):**
- Ícone identificador (customizável por agente)
- Nome do agente
- Subtítulo descritivo em cor de destaque
- Parágrafo explicativo
- Lista de capabilities (3-5 bullet points)
- CTA de ação principal
- Badge de status (ATIVO/INATIVO)

**Interação com agente (modos suportados pelo produto):**
- Modo `conversation`: pergunta em linguagem natural -> timeline de mensagens, com streaming opcional
- Modo `action`: formulário guiado por schema -> resultado em markdown ou painel estruturado
- Resultados `structured_json` usam renderer especializado; fallback controlado quando não houver renderer dedicado

### Dashboard de Performance vs CDI

**Nota:** O protótipo atual não inclui tela de dashboard de performance financeira (resultado vs CDI). Esta é uma funcionalidade core do PRD (FR24-FR27).

**Sugestão de posicionamento:**
- Pode ser integrada como seção acima do ecossistema de IAs na tela principal, substituindo ou complementando a saudação de boas-vindas
- Ou pode ser uma tela/tab dedicada acessível pela navegação
- Decisão final a ser tomada durante implementação, respeitando a hierarquia: resultado financeiro deve ser visível logo ao abrir a plataforma (princípio "resultado visível primeiro")

### Design Rationale

1. **Layout 2 colunas (conteúdo + jornada):** Separa claramente o valor operacional (agentes, educação) da progressão pessoal (gamificação, ranking). O trader vê o que pode fazer à esquerda e como está evoluindo à direita.
2. **Cards de agentes como unidade principal:** Cada agente é um "produto" com identidade própria. O grid de cards permite escalar (adicionar novos agentes) sem redesign.
3. **Gamificação sempre visível:** Sidebar fixa com XP, rank, streak, missões e leaderboard garante que o engajamento está sempre presente sem ser invasivo.
4. **Educação integrada mas separada:** Educação (aulas ao vivo via Zoom, vídeos gravados via Panda Video, biblioteca de materiais) tem sua própria seção com tabs, mantendo o conteúdo organizado sem poluir o dashboard principal de agentes.
5. **Dark theme:** Alinhado com plataformas financeiras (TradingView, Binance) e preferência do segmento. Transmite sofisticação e profissionalismo tech.
6. **Sem sidebar de navegação lateral:** Layout mais limpo, conteúdo aproveitando largura máxima. Navegação via contexto (tabs, links nos cards).

### Implementation Approach

- Implementar fielmente o layout do protótipo Base44
- shadcn/ui + Tailwind CSS como base (conforme Design System Foundation)
- Dark theme como padrão (ajustar tokens do shadcn/ui)
- Cards de agentes como componente reutilizável (dados vêm do cadastro admin)
- Sidebar de gamificação como componente fixo na coluna direita
- Educação como módulo separado com tabs próprios
- Responsividade: mobile empilha colunas (conteúdo primeiro, jornada depois)

## User Journey Flows

### Jornada 1: Onboarding (Todos os Traders)

**Trigger:** Compra no Hotmart → webhook cria conta → email com credenciais

```mermaid
flowchart TD
    A[Compra no Hotmart] --> B[Webhook cria conta]
    B --> C[Email com credenciais temporárias]
    C --> D[Primeiro acesso à plataforma]
    D --> E[Tela: Trocar Senha]
    E --> F[Nova senha definida]
    F --> G[Tela: Termos de Uso + Disclaimer de Risco]
    G -->|Aceita| H[Tela: Assessment de Nível]
    G -->|Recusa| G1[Não pode prosseguir — exibe explicação]
    H --> I[Quiz: 3-5 perguntas sobre experiência]
    I --> J{Classificação}
    J -->|Iniciante| K[Configura nível iniciante — conteúdo simplificado]
    J -->|Intermediário| L[Configura nível intermediário — conteúdo padrão]
    J -->|Avançado| M[Configura nível avançado — conteúdo completo]
    K --> N[Dashboard Principal — primeira vez]
    L --> N
    M --> N
    N --> O[Resumo narrativo de boas-vindas + ecossistema de IAs]
```

**Detalhes do fluxo:**
- **Trocar senha:** Campo senha atual (temporária) + nova senha + confirmação. Validação de força mínima.
- **Termos de uso:** Scroll obrigatório + checkbox de aceite. Disclaimer de risco financeiro em destaque. Obrigatório — sem aceite, sem acesso.
- **Assessment:** Quiz rápido (3-5 perguntas):
  - Já operou na bolsa? (Nunca / Pouco / Regularmente)
  - Conhece análise técnica? (Não / Básico / Intermediário / Avançado)
  - Qual seu objetivo principal? (Aprender / Recuperar confiança / Consistência)
  - Quanto tempo opera por dia? (Não opero / < 1h / 1-4h / > 4h)
  - Resultados últimos 6 meses? (Nunca operei / Prejuízo / Empate / Lucro)
- **Configuração automática:** Nível de conteúdo educacional e complexidade das análises dos agentes ajustados pelo resultado.
- **Máximo 4 telas** do primeiro acesso ao dashboard: senha → termos → assessment → dashboard.

### Jornada 2: Lucas — Iniciante

**Trigger:** Pós-onboarding, classificado como iniciante

```mermaid
flowchart TD
    A[Abre dashboard] --> B[Resumo narrativo do dia]
    B --> C{Primeira vez?}
    C -->|Sim| D[Mensagem de boas-vindas + explicação da plataforma]
    C -->|Não| E[Resumo: operações dos agentes + resultado]
    D --> F[Ecossistema de IAs — cards dos agentes]
    E --> F
    F --> G{Ação do trader}
    G -->|Explorar agente| H[Clica no card → tela do agente]
    H --> I{Modo de interação}
    I -->|Proativo| J[Seleciona ativo → recebe análise automática]
    I -->|Conversacional| K[Faz pergunta → resposta streaming]
    G -->|Ver educação| L[Educação — aulas ao vivo Zoom / vídeos gravados Panda Video]
    G -->|Ver jornada| M[Sidebar: XP, rank, missões, leaderboard]
    G -->|Completar missão| N[Ação da missão → XP creditado → animação]
    J --> O[Card de insight com probabilidade + recomendação]
    K --> O
    O --> P{Resultado da operação}
    P -->|Lucro| Q[Animação de celebração + atualiza dashboard]
    P -->|Perda| R[Linguagem neutra + contexto estatístico]
```

**Pontos críticos:**
- Dashboard carrega < 3s com resumo narrativo pronto
- Primeiro contato com agente deve ser em 1 clique a partir do dashboard
- Trader observa resultados, agentes operam — dados via input do operador
- Educação sempre acessível mas não imposta

### Jornada 3: Carla — Intermediária

**Trigger:** Pós-onboarding, classificada como intermediária

```mermaid
flowchart TD
    A[Abre dashboard] --> B[Resumo narrativo + recomendação ativa]
    B --> C[Card de recomendação: ativo, entrada, stop, alvo, probabilidade]
    C --> D{Ação da trader}
    D -->|Aceita recomendação| E[Executa operação externamente]
    D -->|Quer mais análise| F[Abre agente → análise detalhada]
    D -->|Ignora| G[Continua navegando]
    E --> H[Registra execução no sistema]
    F --> I{Modo de interação}
    I -->|Proativo| J[Seleciona ativo → análise completa]
    I -->|Conversacional| K[Pergunta: por que esta recomendação?]
    J --> L[Análise com explicação detalhada]
    K --> L
    L --> M[Sistema identifica padrão de erro]
    M --> N[Notificação: ajuste de risco sugerido]
    N --> O{Trader aceita ajuste?}
    O -->|Sim| P[Risco ajustado automaticamente]
    O -->|Não| Q[Mantém configuração atual]
    P --> R[Dashboard atualizado com novo perfil de risco]
```

**Pontos críticos:**
- Recomendação com probabilidade histórica é o diferencial para Carla
- Explicação do "por quê" é essencial — ela precisa entender para confiar
- Identificação de padrão de erro é o momento "aha!" — destacar visualmente
- Ajuste de risco deve ser sugerido, não forçado — Carla precisa sentir controle

### Jornada 4: Ricardo — Operador (Input de Dados)

**Trigger:** Diário, durante/após horário de mercado

```mermaid
flowchart TD
    A[Login como Operador] --> B[Painel do Operador]
    B --> C[Formulário de input de dados]
    C --> D[Preenche: ativo, tipo, entrada, saída, volume, P&L, timestamp]
    D --> E{Validação}
    E -->|Dados válidos| F[Preview dos dados inseridos]
    E -->|Erro| G[Destaca campos com erro + mensagem específica]
    G --> D
    F --> H{Confirma?}
    H -->|Sim| I[Dados salvos + processamento]
    H -->|Não| J[Volta para edição]
    I --> K[Dados integrados nos dashboards dos traders]
    I --> L[Dados alimentam aprendizado dos agentes]
    K --> M[Notificação: dados do dia atualizados]
```

**Pontos críticos:**
- Formulário deve ser eficiente — Ricardo faz isso diariamente
- Validação rigorosa mas com mensagens claras (não travar, orientar)
- Preview antes de confirmar — dados incorretos afetam todos os traders
- Possibilidade de input batch (múltiplas operações de uma vez)

### Jornada 5: Admin — Gestão da Plataforma

**Trigger:** Sob demanda, gestão diária/semanal

```mermaid
flowchart TD
    A[Login como Admin] --> B[Painel Admin]
    B --> C{Ação}
    C -->|Gerenciar agentes| D[CRUD Agentes de IA]
    C -->|Gerenciar educação| E[CRUD Aulas / Biblioteca]
    C -->|Ver métricas| F[Dashboard de Métricas]
    C -->|Gerenciar usuários| G[Lista de Usuários]
    D --> D1[Cadastrar: nome, descrição, tipo, capabilities, config]
    D --> D2[Ativar/Desativar agente]
    D --> D3[Editar configurações]
    E --> E1[Agendar aula ao vivo: título, professor, categoria, horário]
    E --> E2[Upload de materiais: PDFs, planilhas]
    E --> E3[Configurar conteúdo por nível]
    F --> F1[MRR, churn, assinantes ativos, DAU/MAU]
    F --> F2{Alerta de métrica crítica?}
    F2 -->|Sim| F3[Destaque visual + recomendação de ação]
    F2 -->|Não| F4[Dashboard normal]
    G --> G1[Visualizar perfil, histórico, status da assinatura]
```

**Pontos críticos:**
- CRUD de agentes deve ser intuitivo — admin cadastra agentes sem conhecimento técnico
- Métricas com alertas visuais quando limites críticos são atingidos (churn > 5%)
- Gestão de conteúdo educacional com preview antes de publicar

### Jornada 6: Suporte (Edge Case)

**Trigger:** Trader com problema aciona chat de suporte

```mermaid
flowchart TD
    A[Trader encontra problema] --> B[Abre chat de suporte embeddado]
    B --> C[Descreve problema]
    C --> D[Atendente acessa histórico do trader]
    D --> E{Tipo de problema}
    E -->|Dados não atualizados| F[Explica ciclo de atualização do operador]
    E -->|Erro na plataforma| G[Registra bug + workaround]
    E -->|Dúvida operacional| H[Orienta com base no nível do trader]
    E -->|Problema de assinatura| I[Verifica status Hotmart]
    F --> J[Trader entende e aguarda]
    G --> K[Escala para time técnico]
    H --> L[Trader resolve dúvida]
    I --> M[Resolve ou escala para Hotmart]
```

### Journey Patterns

**Padrões de Navegação (consistentes em todas as jornadas):**
- Dashboard como ponto central — todas as jornadas partem e retornam ao dashboard
- Cards como unidade de ação — cada agente, aula ou missão é acessível via card
- Sidebar de jornada sempre visível — contexto de progressão constante

**Padrões de Decisão:**
- Agentes apresentam recomendação com dados (probabilidade, entrada, alvo, stop) — trader decide se aceita
- Ajustes de risco são sugeridos, nunca forçados — trader mantém sensação de controle
- Assessment classifica automaticamente, trader pode reclassificar manualmente depois

**Padrões de Feedback:**
- Toda ação do trader gera resposta visual imediata (< 500ms)
- Agentes processando mostram indicador de progresso (pensando → analisando → pronto)
- Resultados financeiros positivos: animação de celebração
- Resultados negativos: linguagem neutra com contexto estatístico
- Missões completadas: XP creditado com micro-animação
- Dados do operador publicados: notificação para traders

### Flow Optimization Principles

1. **Máximo 4 telas no onboarding:** Senha → Termos → Assessment → Dashboard. Nenhum tutorial, nenhuma apresentação longa. O dashboard é o tutorial.
2. **1 clique para agente:** Do dashboard ao agente em 1 clique (card → tela do agente). Sem menus intermediários, sem modais de confirmação.
3. **Resumo narrativo como âncora:** Toda sessão começa com resumo do que aconteceu. O trader nunca abre a plataforma sem contexto.
4. **Feedback imediato em tudo:** Nenhuma ação sem resposta visual. Se demorar, mostrar progresso. Se falhar, explicar por quê.
5. **Recuperação de erro graciosa:** Formulários não perdem dados. Validação em tempo real. Mensagens de erro específicas e orientadoras.

## Component Strategy

### Design System Components (shadcn/ui)

**Componentes disponíveis que serão utilizados diretamente:**

| Componente shadcn/ui | Uso no ai-finance-app |
|---------------------|----------------------|
| Card | Base para cards de agentes, missões, aulas, materiais |
| Button | CTAs, ações, navegação |
| Badge | Status (ATIVO/INATIVO), categorias (Trading, Macro, Cripto), AO VIVO |
| Avatar | Foto do usuário, ícones de rank no leaderboard |
| Progress | Barra de XP, progresso de missões e desafios |
| Tabs | Navegação Educação (Início/Cursos/Gravações), seções do admin |
| Dialog | Confirmações, termos de uso, modais de ação |
| Form / Input | Assessment, formulário do operador, CRUD admin |
| Table | Leaderboard, lista de usuários, histórico de operações |
| Sheet | Painéis auxiliares mobile |
| Tooltip | Explicação de termos técnicos financeiros |
| Checkbox | Aceite de termos, missões completadas |
| Select | Seleção de ativos, mercados, filtros |
| Textarea | Input conversacional com agentes |
| Skeleton | Loading states de cards e dashboard |
| Alert | Alertas de métricas críticas, notificações |
| Separator | Divisão entre seções do dashboard |
| ScrollArea | Scroll da sidebar de gamificação, chat com agentes |
| Charts (Recharts) | Gráficos de performance, comparativo CDI |

**Gap Analysis — Componentes que NÃO existem no shadcn/ui:**

Todos os componentes específicos do domínio (fintech + IA + gamificação) precisam ser construídos como custom, usando shadcn/ui como base.

### Custom Components

#### AgentCard

**Purpose:** Representar um agente de IA no ecossistema do dashboard.
**Usage:** Grid de agentes na tela principal (2 colunas).
**Anatomy:**
- Ícone do agente (customizável)
- Nome do agente (H3)
- Subtítulo descritivo (cor de destaque, Body Small)
- Parágrafo explicativo (Body)
- Lista de capabilities (3-5 bullet points, Body Small)
- CTA de ação principal (link com seta →)
- Badge de status (ATIVO em verde / INATIVO em cinza)
**States:** Default, hover (elevação sutil), loading (skeleton), inactive (opacidade reduzida)
**Dados:** Dinâmicos — vêm do cadastro admin (FR47)
**Accessibility:** role="article", aria-label com nome do agente, CTA focável por teclado

#### AgentPage

**Purpose:** Página dedicada de interação com um agente específico.
**Usage:** Navegação a partir do AgentCard no dashboard.
**Anatomy:**
- Header do agente: ícone, nome, descrição, status, acertividade acumulada
- Área principal dinâmica:
  - `conversation`: chat interface com input livre, histórico e respostas streaming opcionais
  - `action`: formulário guiado, CTA de execução e painel de resultado
- Sidebar com histórico de interações recentes quando `supports_session=true`
**States:** Idle, processando (indicador de progresso: pensando → analisando → pronto), resultado, erro
**Variantes:** Layout adapta conforme `interaction_mode` e `result_mode`
**Accessibility:** Chat com role="log" quando conversacional, mensagens com aria-live="polite", formulário com labels e descrições associadas

#### NarrativeSummary

**Purpose:** Resumo narrativo do dia na abertura do dashboard.
**Usage:** Topo da coluna principal, abaixo da saudação.
**Anatomy:**
- Texto narrativo: "Seus agentes realizaram X operações hoje. Resultado: +R$ Y (+Z%)."
- Destaque do dia (agente que performou melhor, oportunidade identificada)
- Link para detalhes
**States:** Com dados, sem dados (primeiro dia), carregando (skeleton)
**Accessibility:** role="status", aria-live="polite"

#### PerformanceDashboard

**Purpose:** Visualização de performance financeira com comparativo CDI.
**Usage:** Seção do dashboard principal ou página dedicada (FR24-FR27).
**Anatomy:**
- KPI principal: resultado acumulado (Display, Bold) com cor semântica
- Comparativo vs CDI: gráfico de linha (Recharts)
- Taxa de acertividade dos agentes
- Histórico de operações resumido
- Período selecionável (7d, 30d, 90d, total)
**States:** Com dados, sem dados (novo usuário), carregando, erro de dados
**Accessibility:** Gráficos com descrição textual alternativa, dados tabulares disponíveis

#### TradeRecommendation

**Purpose:** Card de recomendação de trade ativa gerada pelos agentes.
**Usage:** Dashboard e página do agente de execução.
**Anatomy:**
- Ativo recomendado (ticker + nome)
- Dados: preço de entrada, stop loss, alvo, probabilidade histórica
- Justificativa resumida do agente
- CTAs: "Executei" / "Ver análise completa" / "Ignorar"
- Timestamp da recomendação
**States:** Ativa, expirada, executada (com resultado), ignorada
**Accessibility:** role="alert" para recomendações novas, dados estruturados

#### GamificationSidebar

**Purpose:** Sidebar de jornada do trader com todos os elementos de gamificação.
**Usage:** Coluna direita (~35%) do dashboard, sempre visível.
**Anatomy — subcomponentes:**

**RankCard:**
- Rank atual (badge visual) + nome do rank
- Barra de progressão para próximo rank
- XP total (Display)
- Label: "para [próximo rank]"

**StreakTracker:**
- Número de dias de sequência (Display, cor de destaque)
- Calendário semanal (S T Q Q S S D) com checks/pendentes
- Mensagem motivacional: "Continue hoje para chegar a X!"

**WeeklyLeaderboard:**
- Header: "Ranking da Semana" + "Top 50"
- Lista: posição, avatar, nome, rank, XP
- Destaque visual para "Você" na lista
- Mensagem: "Você está em #N — ganhe mais XP para subir!"

**WeeklyChallenges:**
- Header: "Desafios da Semana" + progresso (X/Y)
- Cards de desafio: descrição + recompensa XP + barra de progresso

**DailyMissions:**
- Header: "Missões do Dia" + progresso (X/Y)
- Lista de missões: checkbox + descrição + XP
- Completas com strikethrough + check verde

**States:** Carregando (skeleton), com dados, reset semanal/diário
**Accessibility:** Progressos com aria-valuenow/min/max, leaderboard como table

#### EducationSection

**Purpose:** Módulo de educação integrada (aulas ao vivo via Zoom, vídeos gravados via Panda Video, biblioteca de materiais).
**Usage:** Seção "EDUCAÇÃO" no dashboard + página dedicada.
**Anatomy — subcomponentes:**

**LiveClassCard (destaque — Zoom):**
- Badge "AO VIVO AGORA" (vermelho pulsante) + categoria
- Título da aula, professor, dia, horário
- Descrição
- Botão "Entrar na Sala" (link/embed Zoom) + duração

**WeeklySchedule:**
- Grid de cards por aula da semana
- Badge de categoria colorido por tipo
- Badge "AO VIVO" quando aplicável
- Professor, dia, horário, duração
- Link "Ver calendário →"

**RecordingsList (Panda Video):**
- Lista de vídeos gravados via Panda Video com thumbnail, título, duração
- Organizados por assuntos e categorias
- Embed do player Panda Video
- Filtro por categoria

**MaterialLibrary:**
- Lista de materiais com ícone por tipo (PDF vermelho, Excel verde)
- Nome + tipo
- Download direto
- Link "Ver todos os materiais →"

**States:** Aula ao vivo ativa, sem aula ao vivo, carregando
**Accessibility:** Botão "Entrar na Sala" com aria-label descritivo, iFrame com title

#### OperatorPanel

**Purpose:** Painel de input de dados operacionais do bot Nelogica.
**Usage:** Página dedicada para role Operador.
**Anatomy:**
- Formulário de input: ativo, tipo operação, preço entrada, preço saída, volume, P&L, timestamp
- Validação em tempo real por campo
- Preview da operação antes de confirmar
- Histórico de inputs do dia
- Botão "Adicionar outra operação" para input batch
**States:** Vazio, preenchendo, validando, preview, confirmado, erro
**Accessibility:** Labels em todos os campos, mensagens de erro associadas via aria-describedby

#### AdminPanel

**Purpose:** Painel administrativo para sócios.
**Usage:** Página dedicada para role Admin.
**Anatomy — subcomponentes:**

**AgentCRUD:** Formulário para cadastro/edição de agentes (nome, descrição, tipo, capabilities, configurações, status, runtime endpoint, interaction mode, transport mode, result mode, renderer key, supports session, input schema)

**ContentCRUD:** Gestão de aulas ao vivo, gravações e biblioteca de materiais

**MetricsDashboard:** MRR, churn, assinantes, DAU/MAU, engajamento com gráficos e alertas visuais para limites críticos

**UserManagement:** Lista de usuários com busca, filtro por role/status, visualização de perfil

**States:** Carregando, com dados, ação em progresso, confirmação
**Accessibility:** Tables com headers, formulários com labels, alertas com role="alert"

### Component Implementation Strategy

**Princípios de implementação:**
1. Todo componente custom é construído usando primitivos do shadcn/ui + Tailwind
2. Design tokens (cores, espaçamento, tipografia) consistentes em todos os componentes
3. Cada componente tem estados de loading (skeleton), erro e vazio definidos
4. Mobile-first: todo componente funciona em mobile antes de ser otimizado para desktop
5. Acessibilidade (WCAG 2.1 A) em todos os componentes desde o dia 1

**Hierarquia de componentes:**
- **Primitivos:** shadcn/ui (Button, Card, Badge, Input, etc.)
- **Compostos:** Componentes custom que combinam primitivos (AgentCard, TradeRecommendation)
- **Seções:** Agrupamentos de compostos (GamificationSidebar, EducationSection)
- **Páginas:** Layouts completos (Dashboard, AgentPage, AdminPanel)

### Implementation Roadmap

**Todos os componentes são MVP — sem faseamento.** O PRD define "ship everything, iterate fast" como filosofia. Porém, a ordem de implementação prioriza por dependência:

**Camada 1 — Fundação (sem estes, nada funciona):**
- Layout principal (header, 2 colunas, responsivo)
- AgentCard (unidade central do dashboard)
- GamificationSidebar (sempre visível)
- Formulários base (assessment, login, troca de senha)

**Camada 2 — Core Experience (experiência principal):**
- AgentPage (interação com agentes — proativo + conversacional)
- NarrativeSummary (resumo do dia)
- TradeRecommendation (recomendações dos agentes)
- PerformanceDashboard (resultado vs CDI)

**Camada 3 — Ecossistema Completo:**
- EducationSection (educação integrada)
- OperatorPanel (input de dados Nelogica)
- AdminPanel (gestão da plataforma)
- Chat de suporte (widget de terceiro)

## UX Consistency Patterns

### Button Hierarchy

**Níveis de hierarquia:**

| Nível | Estilo | Uso | Exemplo |
|-------|--------|-----|---------|
| Primary | Filled, cor primária | Ação principal da página/card — 1 por contexto | "Entrar na Sala", "Analisar um ativo agora" |
| Secondary | Outlined, cor primária | Ações complementares | "Ver análise completa", "Ver carteira da semana" |
| Ghost/Link | Texto com seta →, sem borda | Navegação contextual nos cards | "Pedir briefing do dia →", "Analisar minha carteira →" |
| Destructive | Filled, cor de erro | Ações irreversíveis (raro no trader, mais no admin) | "Remover agente", "Excluir conta" |
| Icon-only | Ícone sem texto | Ações compactas em toolbars | Dark mode toggle, notificações, avatar menu |

**Regras:**
- Máximo 1 botão Primary por contexto visual (card, seção, modal)
- Ghost/Link é o padrão nos cards de agentes (conforme protótipo Base44)
- Botões Destructive sempre precedidos de confirmação (Dialog)
- Todos os botões têm estado hover, active, disabled e focus visível
- Mobile: botões com min-height 44px (touch target)

### Feedback Patterns

**Feedback de Agentes de IA:**

| Estado | Visual | Duração | Exemplo |
|--------|--------|---------|---------|
| Pensando | Ícone pulsante + "Analisando..." | Até 3s | Agente recebeu request |
| Processando | Barra de progresso + texto descritivo | 3-30s | "Analisando dados de PETR4..." |
| Streaming | Texto aparecendo progressivamente | Variável | Resposta conversacional |
| Resultado | Card de insight completo | Permanente | Análise pronta com dados |
| Erro | Alert com mensagem + retry | Permanente até ação | "Não foi possível analisar. Tentar novamente?" |

**Feedback Financeiro:**

| Contexto | Visual | Comportamento |
|----------|--------|---------------|
| Lucro registrado | Animação de celebração + cor success | Destaque por 3s, depois normaliza |
| Perda registrada | Cor neutra (não error) + contexto estatístico | Sem animação, sem alarme |
| Resultado vs CDI positivo | Indicador verde com seta ↑ | Permanente no dashboard |
| Resultado vs CDI negativo | Indicador neutro com seta ↓ | Sem vermelho alarmante |

**Feedback de Ações do Usuário:**

| Ação | Feedback | Timing |
|------|----------|--------|
| Missão completada | Check verde + XP creditado + micro-animação | Imediato (< 300ms) |
| Rank subiu | Modal de celebração + novo badge | Imediato |
| Streak mantido | Check no dia do calendário | Imediato |
| Dados do operador salvos | Toast de confirmação | Imediato, desaparece em 5s |
| Erro em formulário | Campo em vermelho + mensagem inline | Imediato, em tempo real |
| Ação irreversível | Dialog de confirmação antes de executar | Antes da ação |

**Padrão de Toast/Notificação:**
- Posição: top-right no desktop, top-center no mobile
- Duração: 5s para sucesso, permanente para erro (até dismiss)
- Máximo 3 toasts simultâneos, novos empurram antigos
- Acessibilidade: role="status" para sucesso, role="alert" para erro

### Form Patterns

**Validação:**
- Validação em tempo real (on blur) — não esperar submit
- Mensagem de erro abaixo do campo, em vermelho, com ícone
- Campo com erro: borda vermelha + mensagem via aria-describedby
- Campo válido: sem indicador visual (não poluir com checks verdes)
- Botão de submit desabilitado enquanto houver erro obrigatório

**Layout de Formulários:**
- Labels sempre acima do campo (não placeholder como label)
- Campos obrigatórios marcados com asterisco (*)
- Agrupamento lógico com Separator entre seções
- Mobile: campos full-width, 1 coluna
- Desktop: até 2 colunas para formulários densos (operador, admin)

**Formulários Específicos:**

**Assessment (onboarding):**
- 1 pergunta por tela (wizard)
- Opções como cards selecionáveis (não radio buttons)
- Barra de progresso no topo (step 1/5)
- Botão "Próximo" e "Voltar"
- Sem possibilidade de pular — todas obrigatórias

**Input do Operador (Nelogica):**
- Formulário em 1 tela com campos agrupados
- Validação rigorosa: ativo deve existir, valores numéricos, timestamp válido
- Preview dos dados antes de confirmar (step: preencher → revisar → confirmar)
- Botão "Adicionar outra operação" para batch
- Histórico do dia visível abaixo do formulário

**CRUD Admin:**
- Formulários inline ou em Dialog dependendo da complexidade
- Preview antes de salvar (agentes, aulas)
- Status toggle (ativar/desativar) com confirmação
- Upload de arquivos com drag-and-drop + preview

### Navigation Patterns

**Estrutura de Navegação (conforme protótipo Base44):**

**Desktop:**
- Header fixo: logo + área identificadora + toggle dark mode + avatar com menu dropdown
- Navegação principal via conteúdo do dashboard (cards, links, seções)
- Tabs contextuais dentro de módulos (Educação: Início/Cursos/Gravações)
- Breadcrumb nas páginas internas (Dashboard → Agente → [Nome do Agente])
- Voltar: link "← Voltar" no topo das páginas internas

**Mobile:**
- Header compacto: logo + avatar
- Bottom navigation bar com ícones: Dashboard | Agentes | Educação | Jornada | Menu
- Navegação interna via back button nativo + breadcrumb simplificado
- Sheets bottom-up para ações contextuais

**Padrões de Transição:**
- Navegação entre páginas: transição suave (fade ou slide)
- Abertura de modais/sheets: slide-up com overlay
- Tabs: sem transição (troca instantânea de conteúdo)
- Scroll: suave para âncoras internas

**Deep Linking:**
- Cada página de agente tem URL própria (/agentes/[id])
- Tabs têm URL (/educacao/cursos, /educacao/gravacoes)
- Dashboard é a rota raiz pós-login (/)

### Loading & Empty States

**Loading States:**

| Contexto | Padrão | Detalhe |
|----------|--------|---------|
| Página inteira | Skeleton da estrutura completa | Cards, sidebar, header como skeleton |
| Card individual | Skeleton do card | Mantém layout, conteúdo como blocos cinza pulsantes |
| Agente processando | Indicador de progresso dedicado | Ícone pulsante + texto descritivo da etapa |
| Dados financeiros | Skeleton de números + gráficos | Placeholder numérico com pulso |
| Lista/tabela | Skeleton de linhas | 5 linhas placeholder |

**Regra:** Skeleton sempre reflete a estrutura final do conteúdo. Nunca usar spinner genérico sozinho.

**Empty States:**

| Contexto | Mensagem | Ação |
|----------|----------|------|
| Primeiro acesso (sem dados) | "Seus agentes estão começando a trabalhar. Os resultados aparecerão aqui em breve." | Explorar agentes |
| Sem aulas ao vivo agora | "Nenhuma aula ao vivo no momento. Confira a grade da semana." | Ver grade |
| Sem resultados no período | "Sem operações neste período. Selecione outro intervalo." | Alterar filtro |
| Missões do dia completas | "Parabéns! Todas as missões de hoje estão completas. Volte amanhã!" | - |
| Busca sem resultados | "Nenhum resultado para '[termo]'. Tente outro termo." | Limpar busca |

**Regra:** Todo empty state tem mensagem amigável + sugestão de ação quando possível. Nunca tela em branco.

### Error Patterns

**Níveis de Erro:**

| Nível | Visual | Comportamento | Exemplo |
|-------|--------|---------------|---------|
| Campo inválido | Borda vermelha + mensagem inline | Correção em tempo real | "Valor deve ser numérico" |
| Ação falhou | Toast de erro + retry | Permanente até dismiss | "Erro ao salvar. Tentar novamente?" |
| Agente indisponível | Badge "Indisponível" no card + mensagem | Degradação graciosa | "Este agente está temporariamente fora do ar" |
| Conexão perdida | Banner fixo no topo | Persistente até reconexão | "Sem conexão. Verificando..." |
| Erro crítico | Página de erro com CTA | Reload ou voltar ao dashboard | "Algo deu errado. Voltar ao início" |

**Princípios de erro:**
- Agente indisponível não afeta outros agentes (degradação graciosa)
- Dashboard nunca fica completamente inacessível
- Mensagens de erro específicas e orientadoras (não "Erro 500")
- Formulários nunca perdem dados digitados em caso de erro
- Retry automático para falhas de rede (3x com backoff)

### Real-time Patterns

**Streaming sob demanda (páginas de agentes conversacionais):**
- Indicador visual de conexão/processamento apenas quando o agente usa stream
- Reconnect automático com banner "Reconectando..." apenas durante desconexão de agentes streaming
- Respostas streaming: texto aparece progressivamente (typewriter effect)
- Agentes `action` priorizam resposta determinística sem conexão persistente

**Polling (dashboard):**
- Dados de performance: atualização a cada 60s (background, sem flash)
- Missões/XP: atualização em tempo real quando ação é completada
- Dados do operador: atualização quando novos dados são publicados (evento)

## Responsive Design & Accessibility

### Responsive Strategy

**Abordagem: Mobile-first com otimização para desktop.**

O ai-finance-app é primariamente desktop (operação, análise) mas deve funcionar bem em mobile browser (acompanhamento rápido). A implementação segue mobile-first nos componentes, com media queries que expandem para desktop.

**Desktop (experiência completa):**
- Layout 2 colunas: conteúdo (~65%) + sidebar gamificação (~35%)
- Header fixo com navegação completa
- Cards de agentes em grid 2 colunas
- AgentPage com workspace dinâmico conforme o modo do agente
- Gráficos de performance com detalhamento completo
- Painéis admin e operador com formulários multi-coluna

**Tablet (experiência adaptada):**
- Layout 2 colunas mantido, proporções ajustadas (~60/40)
- Cards de agentes em grid 2 colunas (mais compactos)
- Touch-optimized: botões e áreas clicáveis com min 44px
- Sidebar de gamificação com scroll vertical se necessário

**Mobile (acompanhamento rápido):**
- Layout 1 coluna — conteúdo empilhado verticalmente
- Bottom navigation bar: Dashboard | Agentes | Educação | Jornada | Menu
- Cards de agentes em 1 coluna (full-width)
- Sidebar de gamificação como seção abaixo do conteúdo principal
- AgentPage: experiência principal definida por `interaction_mode`; conversacional full-screen quando aplicável
- Sheets bottom-up para detalhes e ações contextuais
- Gráficos simplificados (KPI numérico > gráfico detalhado)

**Adaptações por conteúdo:**

| Conteúdo | Desktop | Mobile |
|----------|---------|--------|
| Dashboard | 2 colunas + sidebar | 1 coluna, sidebar embaixo |
| Cards de agentes | Grid 2 colunas | Stack 1 coluna |
| AgentPage | Workspace por agente com painel dinâmico | Modo principal definido por `interaction_mode` |
| Educação | Aula destaque + grade + biblioteca lateral | Stack vertical, biblioteca colapsável |
| Leaderboard | Tabela completa com avatar e rank | Lista compacta, top 10 |
| Formulário operador | 2 colunas | 1 coluna |
| Admin | Multi-coluna com sidebar | Stack com menu hambúrguer |

### Breakpoint Strategy

**Breakpoints (Tailwind CSS padrão):**

| Breakpoint | Valor | Uso |
|------------|-------|-----|
| sm | 640px | Ajustes mínimos em mobile grande |
| md | 768px | Tablet — transição para 2 colunas |
| lg | 1024px | Desktop pequeno — layout completo |
| xl | 1280px | Desktop padrão — experiência otimizada |
| 2xl | 1536px | Desktop grande — espaçamento extra |

**Abordagem:** Mobile-first. CSS base é mobile, media queries adicionam complexidade para telas maiores.

**Container:** max-width 1440px com auto margin para telas muito largas.

### Accessibility Strategy

**Nível de conformidade: WCAG 2.1 Nível A** (requisito do PRD)

**Checklist de Acessibilidade por Componente:**

**Contraste:**
- Texto normal: ratio mínimo 4.5:1
- Texto grande (≥18px bold ou ≥24px): ratio mínimo 3:1
- Elementos interativos: ratio mínimo 3:1 contra background
- Validar em light e dark theme

**Navegação por Teclado:**
- Tab navega entre elementos interativos na ordem visual
- Enter/Space ativa botões e links
- Escape fecha modais, sheets e menus
- Setas navegam dentro de listas, tabs e menus
- Focus indicator visível em todos os elementos (outline, não apenas color change)
- Skip link "Ir para conteúdo principal" como primeiro elemento focável

**Semântica HTML:**
- Headings hierárquicos (h1 > h2 > h3) — 1 h1 por página
- Landmarks: header, nav, main, aside, footer
- Listas para itens repetitivos (cards de agentes, missões, leaderboard)
- Tables com thead/th para dados tabulares (leaderboard, métricas)
- Formulários com label associado a cada input via htmlFor

**ARIA (quando HTML semântico não é suficiente):**
- aria-label em botões icon-only (dark mode toggle, avatar menu)
- aria-live="polite" em resumo narrativo e respostas de agentes
- aria-valuenow/min/max em barras de progresso (XP, missões)
- role="alert" em mensagens de erro e recomendações de trade
- role="log" no chat conversacional com agentes
- aria-describedby para mensagens de erro em campos de formulário
- aria-expanded em menus dropdown e acordeões

**Considerações específicas do ai-finance-app:**
- Números financeiros nunca em Caption (12px) — mínimo Body (16px)
- Gráficos com alternativa textual (dados em tabela acessível)
- Status dos agentes: ícone + texto + cor (tripla redundância)
- Animações de celebração respeitam prefers-reduced-motion
- Cores de lucro/perda: nunca apenas verde/vermelho — usar ícone ↑/↓ + texto

### Testing Strategy

**Ambiente de testes:** Browser dev tools + celular real.

**Testes de Responsividade:**

| Teste | Ferramenta | Frequência |
|-------|-----------|------------|
| Layout em breakpoints | Chrome DevTools (Device Mode) | A cada componente novo |
| Touch targets (44px) | Chrome DevTools + celular real | A cada formulário/botão |
| Scroll e overflow | Chrome DevTools + celular real | A cada página |
| Performance mobile | Lighthouse (Chrome DevTools) | Semanal |
| Experiência real | Celular pessoal (iOS/Android) | A cada deploy |

**Testes de Acessibilidade:**

| Teste | Ferramenta | Frequência |
|-------|-----------|------------|
| Contraste de cores | Chrome DevTools (Accessibility panel) | A cada tema/cor nova |
| Navegação por teclado | Tab manual pelo browser | A cada página/fluxo novo |
| Hierarquia de headings | Chrome DevTools (Accessibility tree) | A cada página |
| ARIA e roles | Chrome DevTools (Elements → Accessibility) | A cada componente custom |
| Lighthouse Accessibility | Lighthouse audit | A cada deploy |
| axe DevTools (extensão) | Browser extension | A cada página nova |

**Recomendação:** Instalar extensão axe DevTools no Chrome — identifica problemas de acessibilidade automaticamente durante desenvolvimento.

### Implementation Guidelines

**Para Desenvolvedores:**

**Responsividade:**
- Usar classes Tailwind responsivas: `sm:`, `md:`, `lg:`, `xl:`
- CSS base é mobile — adicionar complexidade via breakpoints maiores
- Unidades relativas (rem) para tipografia e espaçamento
- Imagens com srcset ou next/image para otimização automática
- Testar em Chrome DevTools com throttling de rede (3G) para mobile

**Acessibilidade:**
- HTML semântico primeiro — ARIA apenas quando necessário
- Todo `<img>` tem alt text (vazio `alt=""` se decorativo)
- Todo `<input>` tem `<label>` associado
- Todo botão icon-only tem aria-label
- Focus management em navegação SPA (focus no conteúdo principal após route change)
- prefers-reduced-motion: desabilitar animações de celebração
- prefers-color-scheme: respeitar preferência de dark/light mode do sistema

**Checklist pré-deploy:**
- [ ] Layout funciona em 375px (iPhone SE) até 1920px (desktop full HD)
- [ ] Todos os touch targets ≥ 44px no mobile
- [ ] Tab navigation funciona em todas as páginas
- [ ] Lighthouse Accessibility score ≥ 90
- [ ] Nenhum erro crítico no axe DevTools
- [ ] Testado em celular real (iOS ou Android)
