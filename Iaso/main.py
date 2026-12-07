"""Ponto de entrada (composition root): monta as dependências e inicia a View."""
from controller.controladores import MaterialController, RequisicaoController
from model.dao import Banco, MaterialDAO, RequisicaoDAO
from view.console import ConsoleView


def montar(caminho: str = "hospital.db") -> ConsoleView:
    banco = Banco(caminho)
    mat_dao, req_dao = MaterialDAO(banco), RequisicaoDAO(banco)
    materiais = MaterialController(mat_dao, req_dao)
    requisicoes = RequisicaoController(banco, req_dao, materiais)
    if not materiais.listar():   # dados iniciais na primeira execução
        for nome, un, qtd in [("Gaze estéril", "PC", 200), ("Seringa 10 mL", "UN", 500), ("Luva de procedimento", "CX", 80), ("Álcool 70%", "FR", 40)]:
            materiais.criar(nome, un, qtd)
    return ConsoleView(materiais, requisicoes)


if __name__ == "__main__":
    montar().executar()
