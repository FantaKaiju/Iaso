"""Model: entidades de domínio e exceções da aplicação."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import ClassVar


class AppError(Exception):
    """Base de todos os erros esperados da aplicação."""

class ValidacaoError(AppError): ...
class NaoEncontradoError(AppError): ...
class IntegridadeError(AppError): ...


def _texto(valor, campo: str) -> str:
    valor = str(valor).strip()
    if not valor:
        raise ValidacaoError(f"{campo} é obrigatório.")
    return valor


@dataclass
class Material:
    UNIDADES: ClassVar[tuple] = ("UN", "CX", "PC", "FR", "AM", "ML", "KG")
    nome: str
    unidade: str
    estoque: float = 0.0
    id: int | None = None

    def __post_init__(self):
        self.validar()

    def validar(self) -> None:
        self.nome = _texto(self.nome, "Nome")
        self.unidade = _texto(self.unidade, "Unidade").upper()
        if self.unidade not in self.UNIDADES:
            raise ValidacaoError(f"Unidade inválida. Use: {', '.join(self.UNIDADES)}.")
        if self.estoque < 0:
            raise ValidacaoError("Estoque não pode ser negativo.")


@dataclass
class Requisicao:
    STATUS: ClassVar[tuple] = ("pendente", "atendida", "cancelada")
    material_id: int
    quantidade: float
    setor: str
    status: str = "pendente"
    data: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M"))
    id: int | None = None
    material_nome: str = field(default="", compare=False, repr=False)  # preenchido pelo JOIN

    def __post_init__(self):
        self.validar()

    def validar(self) -> None:
        self.setor = _texto(self.setor, "Setor")
        if self.quantidade <= 0:
            raise ValidacaoError("Quantidade deve ser maior que zero.")
        if self.status not in self.STATUS:
            raise ValidacaoError(f"Status inválido. Use: {', '.join(self.STATUS)}.")

    @property
    def pendente(self) -> bool:
        return self.status == "pendente"

    def transicionar(self, novo: str) -> None:
        """Regra de domínio: só uma requisição pendente muda de status."""
        if novo not in self.STATUS:
            raise ValidacaoError(f"Status inválido. Use: {', '.join(self.STATUS)}.")
        if not self.pendente:
            raise ValidacaoError("Requisição já finalizada; não pode mudar de status.")
        self.status = novo
