"""Erros que viram resposta HTTP com mensagem em português para a tela mostrar."""
from __future__ import annotations


class AppError(Exception):
    status = 400

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.message = message
        if status:
            self.status = status


class NotFoundError(AppError):
    status = 404


class UnauthorizedError(AppError):
    status = 401


class ForbiddenError(AppError):
    status = 403


class ConflictError(AppError):
    status = 409
