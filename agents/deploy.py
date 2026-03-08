"""
Deploy de agentes para o Vertex AI Agent Engine.

Uso:
    python deploy.py <agent_name>              # cria novo deployment
    python deploy.py <agent_name> --update     # atualiza deployment existente (requer --resource-name)
    python deploy.py <agent_name> --resource-name projects/.../reasoningEngines/ID --update

Pré-requisitos:
    gcloud auth application-default login
    pip install google-adk google-cloud-aiplatform[agent_engines] python-dotenv
"""

import argparse
import os
import sys
import subprocess
import shutil
import tempfile
import re
from pathlib import Path
from dotenv import dotenv_values

import vertexai
from vertexai import agent_engines
from vertexai.agent_engines import AdkApp

# ---------------------------------------------------------------------------
# Configurações globais
# ---------------------------------------------------------------------------

BASE_REQUIREMENTS = [
    "google-adk>=1.26.0",
    "google-cloud-aiplatform[agent_engines]>=1.93.0",
    "python-dotenv",
]

DEV_ONLY_PACKAGES = {
    "pytest",
}

# Variáveis reservadas pelo Agent Engine (não podem ser passadas como env_vars)
RESERVED_ENV_VARS = {"GOOGLE_CLOUD_PROJECT", "GOOGLE_CLOUD_LOCATION"}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_env_vars(env_file: Path) -> dict[str, str]:
    """Lê o .env e retorna apenas as variáveis não comentadas."""
    if not env_file.exists():
        print(f"[AVISO] Arquivo .env não encontrado em {env_file}")
        return {}
    vars_ = dotenv_values(env_file)
    print(f"[OK] {len(vars_)} variável(is) carregada(s) do .env:")
    for k, v in vars_.items():
        if v is not None:
            display = str(v)[:20] + "..." if len(str(v)) > 20 else str(v)
            print(f"     {k}={display}")
        else:
            print(f"     {k}=None")
    return dict(vars_)

def get_requirements(agent_dir: Path) -> list[str]:
    """Lê os requirements.txt específicos do agente e junta com os base."""
    reqs = list(BASE_REQUIREMENTS)
    seen_packages = {_extract_package_name(req) for req in reqs}
    
    agent_req_file = agent_dir / "requirements.txt"
    if agent_req_file.exists():
        print(f"[OK] Lendo dependências específicas de {agent_req_file.name} do agente...")
        with open(agent_req_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue

                package_name = _extract_package_name(line)
                if package_name in DEV_ONLY_PACKAGES:
                    print(f"     [INFO] Ignorando dependência de desenvolvimento no deploy: {line}")
                    continue

                if package_name and package_name not in seen_packages:
                    reqs.append(line)
                    seen_packages.add(package_name)
        print(f"     Foram adicionadas dependências locais. Total de requirements: {len(reqs)}")
    return reqs

def _extract_package_name(requirement_line: str) -> str:
    """Extrai o nome base do pacote de uma linha de requirements."""
    cleaned = requirement_line.split("#", 1)[0].strip()
    if not cleaned:
        return ""

    # Remove extras e especificadores de versão/markers.
    match = re.match(r"^\s*([A-Za-z0-9_.-]+)", cleaned)
    return match.group(1).lower() if match else ""

def set_lro_wait_timeout(timeout_seconds: int | None):
    """
    Ajusta o timeout padrão de espera de LROs da google-api-core para este processo.
    A lib usa 900s por padrão; aqui tornamos configurável para deploys mais longos.
    """
    from google.api_core.future import polling as g_polling

    if getattr(g_polling.PollingFuture, "_open_capital_timeout_patched", False):
        g_polling.PollingFuture._open_capital_default_timeout = timeout_seconds
        return

    original_result = g_polling.PollingFuture.result

    def _patched_result(self, timeout=g_polling.PollingFuture._DEFAULT_VALUE, retry=None, polling=None):
        if timeout is g_polling.PollingFuture._DEFAULT_VALUE:
            timeout = getattr(g_polling.PollingFuture, "_open_capital_default_timeout", None)
        return original_result(self, timeout=timeout, retry=retry, polling=polling)

    g_polling.PollingFuture.result = _patched_result
    g_polling.PollingFuture._open_capital_timeout_patched = True
    g_polling.PollingFuture._open_capital_default_timeout = timeout_seconds

def init_vertexai(env_vars: dict[str, str]):
    project_id = env_vars.get("GOOGLE_CLOUD_PROJECT") or os.getenv("GOOGLE_CLOUD_PROJECT")
    location = env_vars.get("AGENT_ENGINE_LOCATION") or os.getenv("AGENT_ENGINE_LOCATION")
    staging_bucket = env_vars.get("AGENT_ENGINE_DEPLOY_BUCKET") or os.getenv("AGENT_ENGINE_DEPLOY_BUCKET")
    
    if not project_id or not location:
        print("[ERRO] GOOGLE_CLOUD_PROJECT e AGENT_ENGINE_LOCATION precisam estar definidos (ambiente ou .env)")
        sys.exit(1)

    vertexai.init(
        project=project_id,
        location=location,
        staging_bucket=staging_bucket,
    )
    print(f"[OK] Vertex AI inicializado — projeto={project_id}, location={location}")

def copy_clean_package(src_dir: Path, dest_base_dir: Path) -> Path:
    """Copia apenas os arquivos não ignorados (respeitando .gitignore) para dest_base_dir."""
    dest_dir = dest_base_dir / src_dir.name
    dest_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        # Pega arquivos rastreados e untracked que NÃO estão ignorados pelo git
        result = subprocess.run(
            ["git", "-C", str(src_dir), "ls-files", "-c", "-o", "--exclude-standard"],
            capture_output=True,
            text=True,
            check=True
        )
        files_to_copy = result.stdout.splitlines()
        
        for file_path_str in files_to_copy:
            src_file = src_dir / file_path_str
            if src_file.is_file():
                dest_file = dest_dir / file_path_str
                dest_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dest_file)
                
    except Exception as e:
        print(f"[AVISO] Falha ao usar git em {src_dir} ({e}). Copiando com filtros básicos de ignorar.")
        shutil.copytree(
            src_dir, 
            dest_dir, 
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns(".venv", "venv", "__pycache__", "*.pyc", ".git", ".env", ".adk", ".pytest_cache")
        )
        
    return dest_dir

# ---------------------------------------------------------------------------
# Deploy / Update
# ---------------------------------------------------------------------------

def deploy(
    agent_name: str,
    env_vars: dict[str, str],
    extra_packages: list[str],
    requirements: list[str],
    custom_display_name: str = None,
    service_account: str | None = None,
):
    """Cria um novo deployment no Agent Engine."""
    import importlib
    agent_module = importlib.import_module(f"{agent_name}.agent")
    root_agent = agent_module.root_agent

    app = AdkApp(agent=root_agent, enable_tracing=False)

    safe_env_vars = {k: v for k, v in env_vars.items() if k not in RESERVED_ENV_VARS}
    display_name = custom_display_name or env_vars.get("AGENT_ENGINE_DISPLAY_NAME") or os.getenv("AGENT_ENGINE_DISPLAY_NAME") or agent_name

    print("\n[...] Iniciando deploy (pode levar alguns minutos)...")
    remote_agent = agent_engines.create(
        app,
        requirements=requirements,
        extra_packages=extra_packages,
        env_vars=safe_env_vars,
        display_name=display_name,
        service_account=service_account,
    )

    print("\n[OK] Deploy concluído!")
    print(f"     Resource name : {remote_agent.resource_name}")
    print(f"     Display name  : {display_name}")
    print(f"\nGuarde o resource name para atualizações futuras:\n  {remote_agent.resource_name}")
    return remote_agent


def update(
    agent_name: str,
    resource_name: str,
    env_vars: dict[str, str],
    extra_packages: list[str],
    requirements: list[str],
    service_account: str | None = None,
):
    """Atualiza um deployment existente no Agent Engine."""
    import importlib
    agent_module = importlib.import_module(f"{agent_name}.agent")
    root_agent = agent_module.root_agent

    app = AdkApp(agent=root_agent, enable_tracing=False)

    safe_env_vars = {k: v for k, v in env_vars.items() if k not in RESERVED_ENV_VARS}
    print(f"\n[...] Atualizando {resource_name} ...")
    
    remote_agent = agent_engines.get(resource_name)
    remote_agent.update(
        agent_engine=app,
        requirements=requirements,
        extra_packages=extra_packages,
        env_vars=safe_env_vars,
        service_account=service_account,
    )

    print("\n[OK] Update concluído!")
    print(f"     Resource name : {remote_agent.resource_name}")
    return remote_agent


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(description="Deploy de agentes no Agent Engine limpo de artefatos")
    parser.add_argument(
        "agent_name",
        type=str,
        help="Nome do agente para realizar o deploy (ex: investment_advisor)",
    )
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
    parser.add_argument(
        "--display-name",
        type=str,
        default=None,
        help="Nome de exibição do agente no Agent Engine (sobrescreve o nome do diretório e variáveis de ambiente)",
    )
    parser.add_argument(
        "--service-account",
        type=str,
        default=None,
        help=(
            "Service Account para execução do Agent Engine. "
            "Se omitido, usa AGENT_ENGINE_SERVICE_ACCOUNT do .env/ambiente quando disponível."
        ),
    )
    parser.add_argument(
        "--wait-timeout-seconds",
        type=int,
        default=3600,
        help="Timeout máximo para aguardar conclusão do LRO de deploy/update. Use 0 para esperar indefinidamente.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    agent_dir = Path(__file__).parent / args.agent_name
    shared_dir = Path(__file__).parent / "shared"
    
    if not agent_dir.is_dir():
        print(f"[ERRO] O agente '{args.agent_name}' não foi encontrado no diretório: {agent_dir}")
        sys.exit(1)

    if args.update and not args.resource_name:
        print("[ERRO] --update requer --resource-name")
        sys.exit(1)

    wait_timeout_seconds = None if args.wait_timeout_seconds == 0 else args.wait_timeout_seconds
    set_lro_wait_timeout(wait_timeout_seconds)
    if wait_timeout_seconds is None:
        print("[OK] Timeout de espera de operação configurado para INDEFINIDO")
    else:
        print(f"[OK] Timeout de espera de operação configurado para {wait_timeout_seconds}s")

    # Carregar o .env do agente original antes de mudar diretórios
    env_file = agent_dir / ".env"
    env_vars = load_env_vars(env_file)
    service_account = (
        args.service_account
        or env_vars.get("AGENT_ENGINE_SERVICE_ACCOUNT")
        or os.getenv("AGENT_ENGINE_SERVICE_ACCOUNT")
    )
    if service_account:
        print(f"[OK] Service Account configurada para runtime do Agent Engine: {service_account}")
    else:
        print("[AVISO] Nenhuma Service Account explícita foi configurada para o runtime do Agent Engine.")

    # Carregar dependências python específicas do agente
    agent_requirements = get_requirements(agent_dir)

    init_vertexai(env_vars)

    # Criação de um ambiente temporário limpo respeitando o .gitignore
    with tempfile.TemporaryDirectory() as temp_dir_str:
        temp_dir = Path(temp_dir_str)
        print(f"\n[OK] Criando cópia limpa do agente em {temp_dir} para upload...")

        # Copia o agente e a pasta shared de forma limpa
        copy_clean_package(agent_dir, temp_dir)
        if shared_dir.is_dir():
            copy_clean_package(shared_dir, temp_dir)

        # Garante que o Python vai importar os módulos a partir da raiz temporária
        # (onde vivem os pacotes "agent_name" e "shared").
        sys.path.insert(0, str(temp_dir))

        # Importante: `tar.add(file)` preserva o caminho informado.
        # Se enviarmos um caminho absoluto (ex.: /tmp/tmpxyz), o pacote pode
        # ser extraído em subpastas inesperadas no runtime remoto.
        # Por isso, mudamos para o diretório temporário e enviamos caminhos relativos.
        extra_packages = [args.agent_name]
        if shared_dir.is_dir():
            extra_packages.append("shared")

        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        try:
            if args.update:
                update(
                    args.agent_name,
                    args.resource_name,
                    env_vars,
                    extra_packages,
                    agent_requirements,
                    service_account=service_account,
                )
            else:
                deploy(
                    args.agent_name,
                    env_vars,
                    extra_packages,
                    agent_requirements,
                    args.display_name,
                    service_account=service_account,
                )
        finally:
            os.chdir(old_cwd)
