class ServiceError(Exception):
    def __init__(self, detail: str, *, field: str | None = None):
        super().__init__(detail)
        self.field = field


class ValidationError(ServiceError):
    status_code = 400
    error_code = "VALIDATION_ERROR"


class NotFoundError(ServiceError):
    status_code = 404
    error_code = "NOT_FOUND"

    def __init__(self, detail: str, *, entity: str, record_id: int):
        super().__init__(detail)
        self.entity = entity
        self.record_id = record_id


class ConflictError(ServiceError):
    status_code = 409
    error_code = "CONFLICT"


class ServiceUnavailableError(ServiceError):
    status_code = 503
    error_code = "SERVICE_UNAVAILABLE"
