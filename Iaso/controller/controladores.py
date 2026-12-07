"""Controller: regras de negócio entre a View e o Model (nunca imprime nem lê do teclado)."""
from __future__ import annotations
from model.dao import Banco, MaterialDAO, RequisicaoDAO
from model.entidades import Material, NaoEncontradoError, Requisicao, ValidacaoError


def _num(valor) -> float:
    try:
        return float(str(valor).replace(",", "."))
    except ValueError:
        raise ValidacaoError("Número inválido.") from None


def _vazio(v) -> bool:
    return v is None or str(v).strip() == ""


class MaterialController:
    def __init__(self, materiais: MaterialDAO, requisicoes: RequisicaoDAO):
        self._mat, self._req = materiais, requisicoes

    def listar(self) -> list[Material]:
        return self._mat.listar()

    def obter(self, id_: int) -> Material:
        m = self._mat.buscar(id_)
        if m is None:
            raise NaoEncontradoError(f"Material {id_} não encontrado.")
        return m

    def criar(self, nome, unidade, estoque) -> Material:
        return self._mat.inserir(Material(nome, unidade, _num(estoque)))

    def atualizar(self, id_: int, nome=None, unidade=None, estoque=None) -> Material:
        m = self.obter(id_)
        if not _vazio(nome): m.nome = nome
        if not _vazio(unidade): m.unidade = unidade
        if not _vazio(estoque): m.estoque = _num(estoque)
        m.validar()
        self._mat.atualizar(m)
        return m

    def excluir(self, id_: int) -> None:
        self.obter(id_)
        if self._req.contar_por_material(id_):
            raise ValidacaoError("Material possui requisições; exclua-as antes.")
        self._mat.excluir(id_)


class RequisicaoController:
    def __init__(self, banco: Banco, requisicoes: RequisicaoDAO, materiais: MaterialController):
        self._banco, self._req, self._mat = banco, requisicoes, materiais

    def listar(self) -> list[Requisicao]:
        return self._req.listar()

    def obter(self, id_: int) -> Requisicao:
        r = self._req.buscar(id_)
        if r is None:
            raise NaoEncontradoError(f"Requisição {id_} não encontrada.")
        return r

    def _ajustar_estoque(self, material_id: int, delta: float) -> None:
        """delta > 0 retira do estoque; delta < 0 devolve."""
        m = self._mat.obter(material_id)
        if delta > m.estoque:
            raise ValidacaoError(f"Estoque insuficiente (disponível: {m.estoque:g} {m.unidade}).")
        self._mat.atualizar(material_id, estoque=m.estoque - delta)

    def criar(self, material_id, quantidade, setor) -> Requisicao:
        r = Requisicao(int(material_id), _num(quantidade), setor)   # valida antes de tocar no estoque
        with self._banco.transacao():
            self._ajustar_estoque(r.material_id, r.quantidade)
            self._req.inserir(r)
        return self.obter(r.id)

    def atualizar(self, id_: int, quantidade=None, setor=None, status=None) -> Requisicao:
        with self._banco.transacao():
            r = self.obter(id_)
            editando = not (_vazio(quantidade) and _vazio(setor))
            if editando and not r.pendente:
                raise ValidacaoError("Só requisições pendentes podem ser editadas.")
            if not _vazio(quantidade):
                nova = _num(quantidade)
                if nova <= 0: raise ValidacaoError("Quantidade deve ser maior que zero.")
                self._ajustar_estoque(r.material_id, nova - r.quantidade)
                r.quantidade = nova
            if not _vazio(setor): r.setor = setor
            r.validar()
            if not _vazio(status) and status != r.status:
                r.transicionar(status)
                if status == "cancelada":
                    self._ajustar_estoque(r.material_id, -r.quantidade)
            self._req.atualizar(r)
        return self.obter(id_)

    def excluir(self, id_: int) -> None:
        with self._banco.transacao():
            r = self.obter(id_)
            if r.pendente:                       # pendente ainda reserva estoque: devolve
                self._ajustar_estoque(r.material_id, -r.quantidade)
            self._req.excluir(id_)
