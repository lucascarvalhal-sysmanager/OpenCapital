FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app \
    PORT=8080

WORKDIR /app

# Dependencias de sistema usadas por algumas libs Python.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copia e instala requirements globais (raiz)
COPY requirements.txt /app/requirements.txt
RUN pip install --upgrade pip && \
    grep -Ev '^\s*pytest([<>=!~].*)?\s*$' /app/requirements.txt > /tmp/requirements-base.txt && \
    pip install -r /tmp/requirements-base.txt

# Copia e instala requirements específicos do agente
COPY investment_advisor/requirements.txt /app/investment_advisor/requirements.txt
RUN grep -Ev '^\s*pytest([<>=!~].*)?\s*$' /app/investment_advisor/requirements.txt > /tmp/requirements-agent.txt && \
    pip install -r /tmp/requirements-agent.txt

# Copia codigo do agente e utilitarios compartilhados.
COPY investment_advisor /app/agents/investment_advisor
COPY shared /app/shared

EXPOSE 8080

# Inicia API server do ADK para Cloud Run.
CMD ["sh", "-c", "adk api_server --host 0.0.0.0 --port ${PORT:-8080} /app/agents"]
