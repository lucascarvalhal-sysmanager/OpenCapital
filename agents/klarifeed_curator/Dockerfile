# Use a imagem oficial do Python como base
FROM python:3.11-slim

# Evita que o Python gere arquivos .pyc e permite que logs apareçam em tempo real
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Define o diretório de trabalho no container
WORKDIR /app

# Instala dependências de sistema necessárias (lxml/trafilatura podem precisar de libs de C)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libxml2-dev \
    libxslt-dev \
    && rm -rf /var/lib/apt/lists/*

# Copia e instala requirements globais (raiz)
COPY requirements.txt /app/requirements.txt
RUN pip install --upgrade pip && \
    grep -Ev '^\s*pytest([<>=!~].*)?\s*$' /app/requirements.txt > /tmp/requirements-base.txt && \
    pip install --no-cache-dir -r /tmp/requirements-base.txt

# Copia e instala requirements específicos do agente
COPY klarifeed_curator/requirements.txt /app/klarifeed_curator/requirements.txt
RUN grep -Ev '^\s*pytest([<>=!~].*)?\s*$' /app/klarifeed_curator/requirements.txt > /tmp/requirements-agent.txt && \
    pip install --no-cache-dir -r /tmp/requirements-agent.txt

# Copia o código fonte do agente para a pasta /app/agents/klarifeed_curator
# Isso respeita a regra do ADK de buscar agentes dentro de uma pasta base (ex: /app/agents)
COPY klarifeed_curator /app/agents/klarifeed_curator
RUN touch /app/agents/__init__.py

# O Cloud Run Jobs espera que o processo termine após a execução
# Executamos o workflow.py como o entrypoint do Job
# Nota: Usamos o caminho absoluto dentro da estrutura de pacotes para garantir que o Python resolva os imports.
ENTRYPOINT ["python", "-m", "agents.klarifeed_curator.workflow"]
