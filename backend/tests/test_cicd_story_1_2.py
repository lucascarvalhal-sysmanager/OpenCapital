from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_backend_workflow_uses_current_gcp_actions_and_no_legacy_cloudsql_secrets() -> None:
    content = _read(".github/workflows/backend-ci-cd.yml")
    assert "google-github-actions/auth@v3" in content
    assert "google-github-actions/setup-gcloud@v3" in content
    assert "google-github-actions/deploy-cloudrun@v3" in content
    assert "DATABASE_URL" not in content
    assert "SECRET_KEY" not in content


def test_backend_workflow_deploys_firebase_rules_only_on_push() -> None:
    content = _read(".github/workflows/backend-ci-cd.yml")
    assert "firebase deploy" in content
    assert "if: github.event_name == 'push' && github.ref == 'refs/heads/dev'" in content
    assert "if: github.event_name == 'push' && github.ref == 'refs/heads/main'" in content


def test_local_deploy_scripts_removed_in_favor_of_pipeline_only() -> None:
    assert not (ROOT / "infra/scripts/deploy-frontend.sh").exists()
    assert not (ROOT / "infra/scripts/deploy-backend.sh").exists()


def test_workflows_reject_placeholder_or_localhost_urls_in_all_envs() -> None:
    frontend = _read(".github/workflows/frontend-ci-cd.yml")
    backend = _read(".github/workflows/backend-ci-cd.yml")

    assert "localhost:8000" in frontend
    assert "127.0.0.1:8000" in frontend
    assert "localhost:3000" in backend
    assert "127.0.0.1:3000" in backend

    # PRD must enforce the same placeholder validation guardrails as DEV.
    assert frontend.count("localhost:8000") >= 2
    assert backend.count("localhost:3000") >= 2
