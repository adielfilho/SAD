"""Exceções de domínio para o núcleo matemático DEMATEL."""

from __future__ import annotations


class DematelCoreError(Exception):
    """Erro de validação matemática ou estrutural no cálculo DEMATEL."""

    def __init__(self, code: str, message: str, field: str | None = None) -> None:
        self.code = code
        self.message = message
        self.field = field
        super().__init__(message)
