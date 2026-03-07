"""
Deploy do investment_advisor para o Vertex AI Agent Engine.

Uso:
    python deploy.py              # cria novo deployment
    python deploy.py --update     # atualiza deployment existente (requer --resource-name)
    python deploy.py --resource-name projects/.../reasoningEngines/ID --update

Pré-requisitos:
    gcloud auth application-default login
    pip install google-adk google-cloud-aiplatform[agent_engines] python-dotenv
"""

import argparse
import os
import sys
from pathlib import Path
from dotenv import dotenv_values

import vertexai
from vertexai import agent_engines
from vertexai.agent_engines import AdkApp

# ---------------------------------------------------------------------------
# Configurações
# ---------------------------------------------------------------------------
PROJECT_ID      = os.getenv("GOOGLE_CLOUD_PROJECT")
LOCATION        = os.getenv("AGENT_ENGINE_LOCATION")
STAGING_BUCKET  = os.getenv("AGENT_ENGINE_DEPLOY_BUCKET")
DISPLAY_NAME    = os.getenv("AGENT_ENGINE_DISPLAY_NAME")

# Pacotes locais extras a empacotar junto com o agente
EXTRA_PACKAGES = [
    str(Path(__file__).parent.parent / "shared"),  # módulo shared/
]

REQUIREMENTS = [
    "google-adk>=1.26.0",
    "google-cloud-aiplatform[agent_engines]>=1.93.0",
    "python-dotenv",
]

ENV_FILE = Path(__file__).parent / ".env"

# Variáveis reservadas pelo Agent Engine (não podem ser passadas como env_vars)
RESERVED_ENV_VARS = {"GOOGLE_CLOUD_PROJECT", "GOOGLE_CLOUD_LOCATION"}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_env_vars() -> dict[str, str]:
    """Lê o .env e retorna apenas as variáveis não comentadas."""
    if not ENV_FILE.exists():
        print(f"[AVISO] Arquivo .env não encontrado em {ENV_FILE}")
        return {}
    vars_ = dotenv_values(ENV_FILE)
    print(f"[OK] {len(vars_)} variável(is) carregada(s) do .env:")
    for k, v in vars_.items():
        display = v[:20] + "..." if v and len(v) > 20 else v
        print(f"     {k}={display}")
    return dict(vars_)


def init_vertexai():
    vertexai.init(
        project=PROJECT_ID,
        location=LOCATION,
        staging_bucket=STAGING_BUCKET,
    )
    print(f"[OK] Vertex AI inicializado — projeto={PROJECT_ID}, location={LOCATION}")


# ---------------------------------------------------------------------------
# Deploy / Update
# ---------------------------------------------------------------------------

def deploy(env_vars: dict[str, str]):
    """Cria um novo deployment no Agent Engine."""
    from agent import root_agent  # importa o agente do diretório local

    app = AdkApp(agent=root_agent, enable_tracing=False)

    safe_env_vars = {k: v for k, v in env_vars.items() if k not in RESERVED_ENV_VARS}
    print("\n[...] Iniciando deploy (pode levar alguns minutos)...")
    remote_agent = agent_engines.create(
        app,
        requirements=REQUIREMENTS,
        extra_packages=EXTRA_PACKAGES,
        env_vars=safe_env_vars,
        display_name=DISPLAY_NAME,
    )

    print("\n[OK] Deploy concluído!")
    print(f"     Resource name : {remote_agent.resource_name}")
    print(f"     Display name  : {DISPLAY_NAME}")
    print(f"\nGuarde o resource name para atualizações futuras:\n  {remote_agent.resource_name}")
    return remote_agent


def update(resource_name: str, env_vars: dict[str, str]):
    """Atualiza um deployment existente no Agent Engine."""
    from agent import root_agent  # importa o agente do diretório local

    app = AdkApp(agent=root_agent, enable_tracing=False)

    safe_env_vars = {k: v for k, v in env_vars.items() if k not in RESERVED_ENV_VARS}
    print(f"\n[...] Atualizando {resource_name} ...")
    remote_agent = agent_engines.get(resource_name)
    remote_agent.update(
        agent_engine=app,
        requirements=REQUIREMENTS,
        extra_packages=EXTRA_PACKAGES,
        env_vars=safe_env_vars,
    )

    print("\n[OK] Update concluído!")
    print(f"     Resource name : {remote_agent.resource_name}")
    return remote_agent


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(description="Deploy do investment_advisor no Agent Engine")
    parser.add_argument(
        "--update",
        action="store_true",
        help="Atualiza um deployment existente ao invés de criar um novo",
    )
    parser.add_argument(
        "--resource-name",
        type=str,
        default=os.environ.get("AGENT_RESOURCE_NAME", ""),
        help="Resource name do agente existente (obrigatório com --update). "
             "Ex: projects/123/locations/us-central1/reasoningEngines/456",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    if args.update and not args.resource_name:
        print("[ERRO] --update requer --resource-name")
        sys.exit(1)

    # Garante que o diretório do agente e o diretório pai (agents/) estão no path
    sys.path.insert(0, str(Path(__file__).parent))
    sys.path.insert(0, str(Path(__file__).parent.parent))

    init_vertexai()
    env_vars = load_env_vars()

    if args.update:
        update(args.resource_name, env_vars)
    else:
        deploy(env_vars)
