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

### 2. Variáveis de Ambiente (local)

Crie/edite `agents/investment_advisor/.env` (baseado em `.env.sample`) com:

```env
# Agent Configurations
GOOGLE_GENAI_USE_VERTEXAI=True
GOOGLE_CLOUD_LOCATION=global
GOOGLE_CLOUD_PROJECT=seu-projeto-gcp

# RAG Engine
RAG_CORPUS=projects/.../locations/.../ragCorpora/...
RAG_ENGINE_LOCATION=us-south1
RAG_CORPUS_NAME=nome-logico-do-corpus
RAG_REPORT_BUCKET=gs://seu-bucket-rag
```

Notas:
* `RAG_CORPUS` é obrigatório para o `recommendation_agent`.
* Em Cloud Run, prefira injetar `RAG_CORPUS` via Secret Manager (`--set-secrets`) em vez de `.env`.

### 3. Setup do RAG

Para criação/atualização do corpus e pipeline de ingestão, utilize:

* `investment_advisor/setup_rag_engine.ipynb`

---

## Deploy no Cloud Run

Na pasta `agents/`:

```bash
PROJECT_ID=pc-open-capital-dev \
REGION=us-central1 \
SERVICE_NAME=investment-advisor-dev \
RUNTIME_SA=agents@pc-open-capital-dev.iam.gserviceaccount.com \
ENV_VARS='GOOGLE_GENAI_USE_VERTEXAI=True,GOOGLE_CLOUD_PROJECT=pc-open-capital-dev,GOOGLE_CLOUD_LOCATION=global,RAG_ENGINE_LOCATION=us-south1,RAG_CORPUS_NAME=investment-advisor-rag,RAG_REPORT_BUCKET=gs://investment-reports' \
SECRETS='RAG_CORPUS=investment-advisor-rag-corpus:latest' \
DEPLOY_FLAGS='--allow-unauthenticated' \
./deploy_cloud_run.sh investment_advisor
```

## Teste de Integração (Cloud Run)

Arquivos:

* `investment_advisor/test_agent_engine_interaction.py`
* `investment_advisor/test_agent.py`

Fluxo do teste:
1. Cria sessão em `/apps/investment_advisor/users/{user}/sessions/{id}`.
2. Envia mensagem em `/run`.
3. Exibe `SESSION_ID` e `AGENT_RESPONSE`.

### Como rodar
Na pasta `ia-finance-app/agents`:

```bash
uv run python -m pytest -q investment_advisor/test_agent.py -s
```

Ou direto no arquivo principal:

```bash
uv run python -m pytest -q investment_advisor/test_agent_engine_interaction.py -s
```

### Variáveis úteis para o teste

```bash
# opcional, se diferente do default do teste
export ADK_API_BASE_URL="https://investment-advisor-dev-1045153646506.us-central1.run.app"

# se o serviço NÃO estiver publico
export CLOUD_RUN_ID_TOKEN="$(gcloud auth print-identity-token)"
```

---

## Próximos Passos (Evolução)

* Adicionar validação de evidência mínima antes de recomendar ativos específicos.
* Padronizar saída com schema estruturado (alocação, risco, horizonte, premissas).
* Criar suíte de testes para validar uso correto das sub-tools (`search_agent` vs `recommendation_agent`) por cenário.

