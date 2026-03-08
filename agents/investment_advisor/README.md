# Investment Advisor Agent

O **Investment Advisor** é um agente de Inteligência Artificial focado em planejamento financeiro e recomendações de investimento alinhadas ao perfil do usuário.  
Ele combina conhecimento proprietário via RAG com busca web para responder dúvidas de mercado e apoiar decisões de alocação.

## Como o Agente Raciocina

A tomada de decisão usa uma arquitetura em camadas:

1. **Contexto do Usuário (State):** o agente principal lê dados de perfil (nome, experiência, tolerância a risco, perfil de investimento, etc.) para personalizar a recomendação.
2. **Especialista de Recomendação (RAG):** quando precisa de tese de carteira e base interna, delega para `recommendation_agent`, que consulta o corpus no Vertex AI RAG.
3. **Especialista de Pesquisa (Web):** quando precisa de dados externos e atualizações de mercado, delega para `search_agent`, que usa `google_search`.
4. **Síntese Final:** o agente principal consolida as evidências e entrega uma resposta orientada a planejamento e risco.

---

## Ferramentas (Tools) Disponíveis

O agente principal orquestra duas sub-tools via `AgentTool`:

### 1. `recommendation_agent`
* **Modelo:** `gemini-2.5-flash`
* **Fonte:** Vertex AI RAG (`retrieve_rag_documentation`)
* **Objetivo:** retornar recomendações com base no corpus interno.
* **Quando usar:** perguntas de carteira recomendada, tese de alocação e conteúdo institucional.

### 2. `search_agent`
* **Modelo:** `gemini-2.5-flash`
* **Fonte:** `google_search`
* **Objetivo:** buscar informações de mercado e fatos atualizados.
* **Quando usar:** perguntas que dependem de dados recentes, notícias ou contexto macro.

---

## Como Configurar e Utilizar

### 1. Pré-requisitos

Na raiz da pasta `agents/`:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Variáveis de Ambiente

Crie/edite `agents/investment_advisor/.env` (baseado em `.env.sample`) com:

```env
# Agent Configurations
GOOGLE_GENAI_USE_VERTEXAI=True
GOOGLE_CLOUD_LOCATION=global
GOOGLE_CLOUD_PROJECT=seu-projeto-gcp

# Agent Engine
AGENT_ENGINE_DISPLAY_NAME=
AGENT_ENGINE_DEPLOY_BUCKET=gs://seu-bucket-deploy
AGENT_ENGINE_LOCATION=us-central1
AGENT_RESOURCE_NAME=projects/.../locations/us-central1/reasoningEngines/...
AGENT_ENGINE_SERVICE_ACCOUNT=

# RAG Engine
RAG_CORPUS=projects/.../locations/.../ragCorpora/...
RAG_ENGINE_LOCATION=us-central1
RAG_CORPUS_NAME=nome-logico-do-corpus
RAG_REPORT_BUCKET=gs://seu-bucket-rag
```

Notas:
* `AGENT_RESOURCE_NAME` é opcional no teste se `AGENT_ENGINE_DISPLAY_NAME` estiver correto.
* `RAG_CORPUS` é obrigatório para o `recommendation_agent`.

### 3. Setup do RAG

Para criação/atualização do corpus e pipeline de ingestão, utilize:

* `investment_advisor/setup_rag_engine.ipynb`

---

## Teste de Integração (Agent Engine)

Arquivos:

* `investment_advisor/test_agent_engine_interaction.py`
* `investment_advisor/test_agent.py` (entrypoint curto)

Fluxo do teste:

1. Resolve o `resource_name` por `AGENT_RESOURCE_NAME` ou `AGENT_ENGINE_DISPLAY_NAME`.
2. Cria sessão remota com `state` do usuário (perfil de investimento).
3. Envia a mensagem: `"Quero informações sobre como investir."`
4. Imprime `SESSION_ID` e `AGENT_RESPONSE`.

### Como rodar

Na pasta `ia-finance-app/agents`:

```bash
uv run python -m pytest -q investment_advisor/test_agent.py -s
```

Ou direto no arquivo principal:

```bash
uv run python -m pytest -q investment_advisor/test_agent_engine_interaction.py -s
```

### Pré-requisitos para o teste remoto

* ADC autenticado: `gcloud auth application-default login`
* Permissão para consultar o Reasoning Engine no projeto
* Dependências instaladas no ambiente

---

## Próximos Passos (Evolução)

* Adicionar validação de evidência mínima antes de recomendar ativos específicos.
* Padronizar saída com schema estruturado (alocação, risco, horizonte, premissas).
* Criar suíte de testes para validar uso correto das sub-tools (`search_agent` vs `recommendation_agent`) por cenário.
