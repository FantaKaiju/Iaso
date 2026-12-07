import unittest
from unittest.mock import patch
from controller.controladores import MaterialController, RequisicaoController
from model.dao import Banco, MaterialDAO, RequisicaoDAO
from model.entidades import AppError, ValidacaoError
from view.console import ConsoleView


class TesteApp(unittest.TestCase):
    def setUp(self):
        b = Banco(":memory:"); md, rd = MaterialDAO(b), RequisicaoDAO(b)
        self.mat = MaterialController(md, rd); self.req = RequisicaoController(b, rd, self.mat)
        self.gaze = self.mat.criar("Gaze", "pc", "10")

    def test_crud_material(self):
        self.assertEqual(self.gaze.unidade, "PC")
        self.mat.atualizar(self.gaze.id, nome="Gaze estéril", estoque="12,5")
        self.assertEqual((self.mat.obter(self.gaze.id).nome, self.mat.obter(self.gaze.id).estoque), ("Gaze estéril", 12.5))
        self.mat.excluir(self.gaze.id); self.assertEqual(self.mat.listar(), [])

    def test_material_duplicado_e_invalido(self):
        with self.assertRaises(AppError): self.mat.criar("Gaze", "UN", 1)
        with self.assertRaises(ValidacaoError): self.mat.criar("X", "ZZ", 1)

    def test_requisicao_baixa_e_devolve_estoque(self):
        r = self.req.criar(self.gaze.id, 4, "UTI")
        self.assertEqual((r.status, r.material_nome, self.mat.obter(self.gaze.id).estoque), ("pendente", "Gaze", 6))
        self.req.atualizar(r.id, quantidade="7"); self.assertEqual(self.mat.obter(self.gaze.id).estoque, 3)
        self.req.atualizar(r.id, status="cancelada"); self.assertEqual(self.mat.obter(self.gaze.id).estoque, 10)
        with self.assertRaises(ValidacaoError): self.req.atualizar(r.id, setor="CC")   # finalizada
        self.req.excluir(r.id); self.assertEqual(self.req.listar(), [])

    def test_regras(self):
        with self.assertRaises(ValidacaoError): self.req.criar(self.gaze.id, 99, "UTI")        # sem estoque
        r = self.req.criar(self.gaze.id, 1, "UTI")
        with self.assertRaises(ValidacaoError): self.mat.excluir(self.gaze.id)                  # tem requisição
        self.req.excluir(r.id); self.assertEqual(self.mat.obter(self.gaze.id).estoque, 10)      # pendente devolve

    def test_view_fluxo_completo(self):
        entradas = iter(["2", "2", "1", "3", "Centro Cirúrgico", "1", "4", "1", "0", "0"])
        with patch("builtins.input", lambda *_: next(entradas)), patch("builtins.print"):
            ConsoleView(self.mat, self.req).executar()
        self.assertEqual(self.req.listar(), [])   # criou e depois excluiu

if __name__ == "__main__":
    unittest.main()
