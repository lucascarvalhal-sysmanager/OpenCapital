# Financial News Extractor Job

Este componente é um **Cron Job** autônomo responsável por alimentar o sistema de curadoria de notícias do KlariFeed. Ele atua como o primeiro passo no fluxo de arquitetura de notícias.

## Objetivo

Monitorar fontes de notícias financeiras (via RSS feeds), extrair o conteúdo integral das matérias (limpando menus, propagandas e rodapés) e salvá-las no banco de dados para posterior processamento pelos Agentes de Inteligência Artificial.

## Arquitetura e Funcionamento

1. **Leitura de RSS:** O script consome a variável de ambiente `RSS_FEEDS` contendo uma lista de URLs separadas por vírgula.
2. **Delta Baseado no Banco (Idempotência):** Para cada notícia encontrada no feed, o script consulta o Firestore (`news_collection`) para verificar se o link já foi processado. Se sim, ele ignora. Isso garante que o Job pode ser rodado a qualquer momento sem duplicar dados.
3. **Extração Full-Text:** Utiliza a biblioteca `trafilatura` (com fallback para `requests`) para entrar na página web da notícia e extrair apenas o "corpo" do texto limpo.
4. **Persistência:** Salva a notícia no Firestore com o status `raw` e `processed = False`.

## Configuração

Crie um arquivo `.env` na raiz desta pasta contendo as URLs dos feeds RSS que deseja monitorar:

```env
RSS_FEEDS="https://g1.globo.com/dynamo/economia/rss2.xml,https://rss.uol.com.br/feed/economia.xml,..."
```

*(Veja o arquivo `.env.sample` para exemplos práticos).*

As credenciais do Google Cloud (para acesso ao Firestore) são obtidas automaticamente pelo `firebase_admin` caso o ambiente já esteja autenticado (ex: rodando no Cloud Run ou com `GOOGLE_APPLICATION_CREDENTIALS` local).

## Fontes Monitoradas Padronizadas

Atualmente, o sistema está configurado para monitorar as seguintes fontes de relevância nacional e internacional:

*   **Nacionais (Brasil):**
    *   **G1 Economia:** Feed geral de notícias econômicas.
    *   **UOL Economia:** Notícias e colunas sobre mercado e finanças.
    *   **Folha de S.Paulo (Mercado):** Cobertura de negócios e economia.
    *   **Agência Brasil (Economia):** Notícias institucionais e oficiais.
    *   **InfoMoney (Mercados):** Foco em bolsa de valores e ativos.
    *   **MoneyTimes:** Notícias de última hora para investidores.
    *   **Valor Econômico (Finanças):** Referência em notícias de finanças e bancos.
    *   **Investing.com Brasil:** Dados e notícias de mercado em tempo real.
*   **Internacionais (Inglês):**
    *   **CNBC News:** Notícias de negócios globais.
    *   **Yahoo Finance:** Cobertura de mercados e portfólios.
    *   **MarketWatch:** Notícias de mercado e insights financeiros.

## Como Executar

Instale as dependências e rode o script Python:

```bash
pip install -r requirements.txt
python job.py
```

## Testes

Os testes unitários validam o comportamento de extração e a persistência no banco simulado (mock). Execute a partir da **raiz do projeto**:

```bash
PYTHONPATH=$(pwd) agents/.venv/bin/pytest jobs/financial_news_extractor/tests/
```
