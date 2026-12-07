"""View: interface de console estilizada. Só lê, exibe e delega ao Controller."""
from __future__ import annotations
import os
from controller.controladores import MaterialController, RequisicaoController
from model.entidades import AppError

os.system("")  # habilita cores ANSI no Windows
AZUL, VERDE, VERM, AMAR, NEG = "1;36", "1;32", "1;31", "1;33", "1"


def cor(txt: str, cod: str) -> str:
    return f"\033[{cod}m{txt}\033[0m"


class ConsoleView:
    def __init__(self, materiais: MaterialController, requisicoes: RequisicaoController):
        self._mat, self._req = materiais, requisicoes

    # ---- utilidades de tela
    def _ler(self, msg: str) -> str:
        return input(cor(f"  {msg}: ", AMAR)).strip()

    def _ler_id(self, msg: str = "ID") -> int:
        try:
            return int(self._ler(msg))
        except ValueError:
            raise AppError("ID deve ser um número inteiro.") from None

    def _ok(self, msg: str): print(cor(f"  ✔ {msg}", VERDE))

    def _tabela(self, cab: list[str], linhas: list[list]):
        if not linhas:
            return print(cor("  (nenhum registro)", AMAR))
        larg = [max(len(str(c)) for c in col) for col in zip(cab, *linhas)]
        fmt = "  " + " │ ".join(f"{{:<{w}}}" for w in larg)
        print(cor(fmt.format(*cab), AZUL))
        print("  " + "─┼─".join("─" * w for w in larg))
        for l in linhas:
            print(fmt.format(*map(str, l)))

    def _menu(self, titulo: str, opcoes: list[str]) -> str:
        print("\n" + cor(f"╔═ {titulo} " + "═" * max(2, 40 - len(titulo)), AZUL))
        for i, o in enumerate(opcoes, 1):
            print(f"  {cor(str(i), AMAR)}) {o}")
        print(f"  {cor('0', AMAR)}) Voltar/Sair")
        return self._ler("Opção")

    def _seguro(self, acao):
        try:
            acao()
        except AppError as e:
            print(cor(f"  ✘ {e}", VERM))

    # ---- fluxo principal
    def executar(self):
        while True:
            op = self._menu("HOSPITAL · REQUISIÇÃO DE MATERIAIS", ["Materiais", "Requisições"])
            if op == "1": self._crud("MATERIAIS", self.mat_listar, self.mat_criar, self.mat_atualizar, self.mat_excluir)
            elif op == "2": self._crud("REQUISIÇÕES", self.req_listar, self.req_criar, self.req_atualizar, self.req_excluir)
            elif op == "0": return print(cor("  Até logo!", VERDE))

    def _crud(self, titulo, listar, criar, atualizar, excluir):
        acoes = {"1": listar, "2": criar, "3": atualizar, "4": excluir}
        while (op := self._menu(titulo, ["Listar", "Criar", "Atualizar", "Excluir"])) != "0":
            if op in acoes: self._seguro(acoes[op])

    # ---- materiais
    def mat_listar(self):
        self._tabela(["ID", "Material", "Unid.", "Estoque"],
                     [[m.id, m.nome, m.unidade, f"{m.estoque:g}"] for m in self._mat.listar()])

    def mat_criar(self):
        m = self._mat.criar(self._ler("Nome"), self._ler("Unidade (UN, CX, PC, FR, AM, ML, KG)"), self._ler("Estoque inicial") or "0")
        self._ok(f"Material {m.id} criado.")

    def mat_atualizar(self):
        self.mat_listar(); id_ = self._ler_id()
        print(cor("  (Enter mantém o valor atual)", AMAR))
        self._mat.atualizar(id_, self._ler("Novo nome"), self._ler("Nova unidade"), self._ler("Novo estoque"))
        self._ok("Material atualizado.")

    def mat_excluir(self):
        self.mat_listar(); self._mat.excluir(self._ler_id()); self._ok("Material excluído.")

    # ---- requisições
    def req_listar(self):
        self._tabela(["ID", "Material", "Qtd", "Setor", "Status", "Data"],
                     [[r.id, r.material_nome, f"{r.quantidade:g}", r.setor, r.status, r.data] for r in self._req.listar()])

    def req_criar(self):
        self.mat_listar()
        r = self._req.criar(self._ler_id("ID do material"), self._ler("Quantidade"), self._ler("Setor solicitante"))
        self._ok(f"Requisição {r.id} criada (estoque reservado).")

    def req_atualizar(self):
        self.req_listar(); id_ = self._ler_id()
        print(cor("  (Enter mantém o valor atual; status: pendente, atendida, cancelada)", AMAR))
        self._req.atualizar(id_, self._ler("Nova quantidade"), self._ler("Novo setor"), self._ler("Novo status"))
        self._ok("Requisição atualizada.")

    def req_excluir(self):
        self.req_listar(); self._req.excluir(self._ler_id()); self._ok("Requisição excluída.")
