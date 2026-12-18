from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.errors import Conflict, InvalidBooking, ServiceError


def error_response(status, code, message, details=None):
    return JSONResponse(
        status_code=status,
        headers={"WWW-Authenticate": "Bearer"} if status == 401 else {},
        content={"error": {
            "code": code,
            "message": message,
            "details": details or [],
            "request_id": uuid4().hex,
        }},
    )


def register_handlers(app: FastAPI):
    @app.exception_handler(ServiceError)
    async def service_error(request: Request, exc: ServiceError):
        if isinstance(exc, InvalidBooking):
            return error_response(422, exc.code, str(exc), exc.details)
        if isinstance(exc, Conflict):
            return error_response(409, exc.code, str(exc))
        codes = {"INVALID_REQUEST": 400, "UNAUTHORIZED": 401, "FORBIDDEN": 403, "NOT_FOUND": 404}
        return error_response(codes.get(exc.code, 500), exc.code, str(exc))

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        details = [
            {
                "field": ".".join(map(str, error["loc"][1:])) or "body",
                "issue": error["type"],
                "message": error["msg"],
            }
            for error in exc.errors()
        ]
        return error_response(422, "VALIDATION_ERROR", "Проверьте параметры запроса", details)
