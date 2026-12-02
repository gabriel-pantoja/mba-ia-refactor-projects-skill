"""Erros de domínio, traduzidos em respostas HTTP pelo middleware de erros."""


class AppError(Exception):
    status_code = 500


class ValidationError(AppError):
    status_code = 400


class AuthenticationError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409
