from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.core.exceptions import AppException
from app.core.firebase import get_storage_bucket


class FileService:
    def generate_signed_download_url(
        self,
        *,
        file_path: str,
        file_name: str,
        expires_in_minutes: int = 10,
    ) -> dict[str, str]:
        normalized_path = file_path.strip()
        if not normalized_path:
            raise AppException(code="INVALID_FILE_PATH", detail="Caminho do arquivo invalido", status_code=400)

        ttl_minutes = expires_in_minutes if expires_in_minutes > 0 else 10
        expires_at = datetime.now(UTC) + timedelta(minutes=ttl_minutes)

        safe_name = (file_name or "material").strip() or "material"
        safe_name = safe_name.replace('"', "")

        try:
            bucket = get_storage_bucket()
            blob = bucket.blob(normalized_path)
            if not blob.exists():
                raise AppException(code="MATERIAL_NOT_FOUND", detail="Material indisponivel", status_code=404)

            download_url = blob.generate_signed_url(
                version="v4",
                expiration=expires_at,
                method="GET",
                response_disposition=f'attachment; filename="{safe_name}"',
            )
        except AppException:
            raise
        except Exception as exc:
            raise AppException(
                code="SIGNED_URL_GENERATION_FAILED",
                detail="Nao foi possivel gerar URL de download",
                status_code=503,
            ) from exc

        return {
            "download_url": str(download_url),
            "expires_at": expires_at.isoformat(),
        }
