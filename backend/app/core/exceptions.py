class AppException(Exception):
    def __init__(self, code: str, detail: str, status_code: int = 400, field: str | None = None) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail
        self.status_code = status_code
        self.field = field
