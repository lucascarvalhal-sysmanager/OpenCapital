# KlariFeed News Creator Agent Workflow

Este componente é o coração intelectual da curadoria de notícias do KlariFeed. Ele orquestra um fluxo de Inteligência Artificial para transformar um amontoado de notícias brutas em artigos completos, autorais e estruturados.

## Objetivo

Ler as notícias financeiras extraídas pelo Job (`financial_news_extractor`), agrupá-las por assuntos similares, analisar o sentimento do mercado e gerar um artigo jornalístico curado para cada assunto identificado.

## Arquitetura e Funcionamento

Este componente implementa uma arquitetura **Sequencial** utilizando o `google-adk` (`SequentialAgent`), dividida em duas grandes inteligências e um *Handoff State* físico.

1. **Leitura do Banco:** O script busca no Firestore (`news_collection`) todas as notícias com status `raw` que ainda não foram processadas.
2. **Classifier Agent (Passo 1):**
   - Utiliza o modelo `gemini-2.5-flash` (rápido e focado em raciocínio analítico).
   - Analisa todas as notícias cruas de uma vez, extrai polaridades e agrupa links que falam do mesmo assunto (ex: "Balanço PETR4").
   - **Handoff em Disco (Callback):** A saída deste agente não transita apenas em memória. Um callback intercepta a resposta e a salva fisicamente em um arquivo Markdown (`news_classifier.md`).
3. **Redator Agent (Passo 2):**
   - Utiliza o modelo `gemini-2.5-pro` (potente e criativo).
   - Um callback de pré-execução lê o arquivo `news_classifier.md` do disco e injeta no contexto.
   - O agente gera um artigo profundo, autoral e com referências para **cada assunto diferente** encontrado no arquivo. Retorna um schema JSON estrito contendo a lista de artigos finais.
4. **Persistência Atômica:** Utilizando um `Batch` do Firestore, o script salva os novos artigos curados (como documentos separados na `news_collection`) e, simultaneamente, marca as notícias brutas originais como `processed = True`. O comportamento atômico impede a geração de notícias duplicadas ou corrompidas em caso de falha de rede.

## Configuração

O Agent Workflow exige que as credenciais de acesso à API do Gemini e ao Firestore estejam configuradas. Siga os passos abaixo:

### 1. Preparar Variáveis de Ambiente
Crie um arquivo `.env` na raiz da pasta `agents/financial_news_curator/` baseado no modelo:

```bash
cp .env.sample .env
```

### 2. Variáveis Obrigatórias
As variáveis que você deve preencher no `.env` são:
- `GOOGLE_API_KEY`: Sua chave de acesso ao Google AI Studio (Gemini).
- `GOOGLE_CLOUD_PROJECT`: O ID do projeto onde o Firestore está instanciado.

### 3. Autenticação Cloud (GCP)
- **Local:** Recomendamos usar o comando `gcloud auth application-default login` para que o Firestore seja acessado sem necessidade de passar caminhos de arquivos JSON. Caso prefira usar uma Service Account, configure a variável `GOOGLE_APPLICATION_CREDENTIALS`.
- **Nuvem (Cloud Run):** Não é necessária configuração extra; o Agente herdará as permissões da Service Account vinculada ao serviço.

## Como Executar

O fluxo pode ser agendado em um Cron (Cloud Scheduler) para rodar logo após o Extrator.

```bash
pip install -r requirements.txt
python workflow.py
```

## Testes

Os testes utilizam `pytest` e validação com *Mocks* para garantir que o fluxo sequencial, a injeção do arquivo Markdown (Handoff) e a persistência em lote do Firestore ocorram conforme o esperado. Execute a partir da **raiz do projeto**:

```bash
PYTHONPATH=$(pwd) agents/.venv/bin/pytest agents/financial_news_curator/tests/
```
