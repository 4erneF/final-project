class ServiceError(Exception):
    code = "INTERNAL_ERROR"


class Unauthorized(ServiceError):
    code = "UNAUTHORIZED"


class Forbidden(ServiceError):
    code = "FORBIDDEN"


class NotFound(ServiceError):
    code = "NOT_FOUND"


class Conflict(ServiceError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class InvalidBooking(ServiceError):
    def __init__(self, field, message, code="VALIDATION_ERROR"):
        super().__init__(message)
        self.code = code
        self.details = [{"field": field, "issue": "business_rule", "message": message}]


class InvalidRequest(ServiceError):
    code = "INVALID_REQUEST"
