"""Model: acesso a dados (padrão DAO). Todo SQL e toda conexão ficam aqui."""
from __future__ import annotations
import sqlite3
from abc import ABC, abstractmethod
from contextlib import contextmanager
from typing import Generic, TypeVar
from .entidades import IntegridadeError, Material, Requisicao

T = TypeVar("T")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS material (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    nome    TEXT NOT NULL UNIQUE,
    unidade TEXT NOT NULL,
    estoque REAL NOT NULL DEFAULT 0 CHECK (estoque >= 0)
);
CREATE TABLE IF NOT EXISTS requisicao (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    material_id INTEGER NOT NULL REFERENCES material (id) ON DELETE RESTRICT,
    quantidade  REAL NOT NULL CHECK (quantidade > 0),
    setor       TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'pendente'
                CHECK (status IN ('pendente', 'atendida', 'cancelada')),
    data        TEXT NOT NULL
);
"""


class Banco:
    """Encapsula a conexão SQLite e as transações (aninháveis)."""

    def __init__(self, caminho: str = "hospital.db"):
        self._conn = sqlite3.connect(caminho)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(ESQUEMA)
        self._nivel = 0

    @contextmanager
    def transacao(self):
        self._nivel += 1
        try:
            yield
            if self._nivel == 1:
                self._conn.commit()
        except Exception:
            if self._nivel == 1:
                self._conn.rollback()
            raise
        finally:
            self._nivel -= 1

    def executar(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        try:
            cur = self._conn.execute(sql, params)
        except sqlite3.IntegrityError as e:
            msg = str(e)
            raise IntegridadeError("Registro duplicado." if "UNIQUE" in msg else
                                   "Registro relacionado a outros dados." if "FOREIGN" in msg else msg) from e
        if not self._nivel:
            self._conn.commit()
        return cur

    def consultar(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        return self._conn.execute(sql, params).fetchall()

    def fechar(self) -> None:
        self._conn.close()


class DAO(ABC, Generic[T]):
    """CRUD genérico (Template Method): subclasses só mapeiam linha <-> entidade."""
    tabela: str
    colunas: tuple[str, ...]

    def __init__(self, banco: Banco):
        self._banco = banco

    @abstractmethod
    def _entidade(self, linha: sqlite3.Row) -> T: ...

    @abstractmethod
    def _valores(self, obj: T) -> tuple: ...

    def _select(self) -> str:
        return f"SELECT t.* FROM {self.tabela} t"

    def inserir(self, obj: T) -> T:
        marcas = ", ".join("?" * len(self.colunas))
        cur = self._banco.executar(
            f"INSERT INTO {self.tabela} ({', '.join(self.colunas)}) VALUES ({marcas})", self._valores(obj))
        obj.id = cur.lastrowid
        return obj

    def buscar(self, id_: int) -> T | None:
        linhas = self._banco.consultar(self._select() + " WHERE t.id = ?", (id_,))
        return self._entidade(linhas[0]) if linhas else None

    def listar(self) -> list[T]:
        return [self._entidade(l) for l in self._banco.consultar(self._select() + " ORDER BY t.id")]

    def atualizar(self, obj: T) -> bool:
        sets = ", ".join(f"{c} = ?" for c in self.colunas)
        cur = self._banco.executar(f"UPDATE {self.tabela} SET {sets} WHERE id = ?", (*self._valores(obj), obj.id))
        return cur.rowcount > 0

    def excluir(self, id_: int) -> bool:
        return self._banco.executar(f"DELETE FROM {self.tabela} WHERE id = ?", (id_,)).rowcount > 0


class MaterialDAO(DAO[Material]):
    tabela, colunas = "material", ("nome", "unidade", "estoque")

    def _entidade(self, l):
        return Material(l["nome"], l["unidade"], l["estoque"], l["id"])

    def _valores(self, m):
        return (m.nome, m.unidade, m.estoque)


class RequisicaoDAO(DAO[Requisicao]):
    tabela, colunas = "requisicao", ("material_id", "quantidade", "setor", "status", "data")

    def _select(self):
        return ("SELECT t.*, m.nome AS material_nome FROM requisicao t "
                "JOIN material m ON m.id = t.material_id")

    def _entidade(self, l):
        return Requisicao(l["material_id"], l["quantidade"], l["setor"], l["status"], l["data"], l["id"], l["material_nome"])

    def _valores(self, r):
        return (r.material_id, r.quantidade, r.setor, r.status, r.data)

    def contar_por_material(self, material_id: int) -> int:
        return self._banco.consultar("SELECT COUNT(*) FROM requisicao WHERE material_id = ?", (material_id,))[0][0]
