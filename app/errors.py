class ServiceError(Exception):
    code = "INTERNAL_ERROR"


class Unauthorized(ServiceError):
    code = "UNAUTHORIZED"


class Forbidden(ServiceError):
    code = "FORBIDDEN"
