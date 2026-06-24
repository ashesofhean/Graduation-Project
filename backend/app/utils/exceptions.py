"""自定义异常 & 全局异常处理"""

from fastapi import Request
from fastapi.responses import JSONResponse


class AppException(Exception):
    """业务异常"""
    def __init__(self, message: str, code: str = "error", status_code: int = 400):
        self.message = message
        self.code = code
        self.status_code = status_code


class NotFoundError(AppException):
    def __init__(self, message: str = "资源不存在"):
        super().__init__(message, code="not_found", status_code=404)


class UnauthorizedError(AppException):
    def __init__(self, message: str = "未登录或token已过期"):
        super().__init__(message, code="unauthorized", status_code=401)


class ForbiddenError(AppException):
    def __init__(self, message: str = "无权限访问"):
        super().__init__(message, code="forbidden", status_code=403)


class ValidationError(AppException):
    def __init__(self, message: str = "参数校验失败"):
        super().__init__(message, code="validation_error", status_code=422)


async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message, "code": exc.code},
    )
