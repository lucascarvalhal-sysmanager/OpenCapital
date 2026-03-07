from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.core.exceptions import AppException
from app.core.firebase import get_storage_bucket


class FileService:
    MAX_UPLOAD_SIZE_BYTES = 15 * 1024 * 1024
    ALLOWED_FILE_TYPES = {
        "application/pdf": "pdf",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
        "text/csv": "csv",
    }

    @staticmethod
    def _detect_extension(*, file_name: str, content_type: str | None) -> str:
        normalized_content_type = (content_type or "").strip().lower()
        if normalized_content_type in FileService.ALLOWED_FILE_TYPES:
            return FileService.ALLOWED_FILE_TYPES[normalized_content_type]

        ext = file_name.rsplit(".", 1)[-1].strip().lower() if "." in file_name else ""
        if ext in {"pdf", "xlsx", "csv"}:
            return ext

        raise AppException(
            code="INVALID_FILE_TYPE",
            detail="Tipo de arquivo nao suportado. Use PDF, XLSX ou CSV",
            status_code=422,
        )

    @staticmethod
    def _sanitize_filename(file_name: str) -> str:
        base_name = (file_name or "material").strip() or "material"
        base_name = base_name.replace('"', "").replace("/", "-").replace("\\", "-")
        return base_name

    def upload_material_file(
        self,
        *,
        file_bytes: bytes,
        file_name: str,
        content_type: str | None = None,
    ) -> dict[str, str | int]:
        if not file_bytes:
            raise AppException(code="EMPTY_FILE", detail="Arquivo vazio", status_code=422)
        if len(file_bytes) > self.MAX_UPLOAD_SIZE_BYTES:
            raise AppException(
                code="FILE_TOO_LARGE",
                detail="Arquivo excede limite de 15MB",
                status_code=422,
            )

        safe_name = self._sanitize_filename(file_name)
        extension = self._detect_extension(file_name=safe_name, content_type=content_type)
        object_name = f"education/materials/{uuid4().hex}.{extension}"

        try:
            bucket = get_storage_bucket()
            blob = bucket.blob(object_name)
            blob.upload_from_string(file_bytes, content_type=content_type or "application/octet-stream")
            bucket_name = getattr(bucket, "name", "")
            file_url = f"gs://{bucket_name}/{object_name}" if bucket_name else object_name
        except AppException:
            raise
        except Exception as exc:
            raise AppException(
                code="FILE_UPLOAD_FAILED",
                detail="Nao foi possivel enviar arquivo para o storage",
                status_code=503,
            ) from exc

        return {
            "storage_path": object_name,
            "file_url": file_url,
            "file_type": extension,
            "file_size": len(file_bytes),
            "file_name": safe_name,
        }

    def delete_file(self, *, file_path: str) -> None:
        normalized_path = file_path.strip()
        if not normalized_path:
            return

        try:
            bucket = get_storage_bucket()
            blob = bucket.blob(normalized_path)
            if blob.exists():
                blob.delete()
        except Exception as exc:
            raise AppException(
                code="FILE_DELETE_FAILED",
                detail="Nao foi possivel remover arquivo do storage",
                status_code=503,
            ) from exc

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
