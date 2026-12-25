"""Testes de cobertura.py: por que um arquivo do pacote ficou de fora do exame, e a ordem de leitura."""
import unittest

import cobertura


class TestMotivo(unittest.TestCase):
    def test_codigo_de_terceiros(self):
        self.assertEqual(cobertura.motivo("vendor/lib.js"), "código de terceiros")

    def test_pasta_de_teste(self):
        self.assertEqual(cobertura.motivo("tests/caso.py"), "testes")

    def test_documentacao(self):
        self.assertEqual(cobertura.motivo("docs/guia.md"), "documentação")

    def test_imagem(self):
        self.assertEqual(cobertura.motivo("imagens/logo.svg"), "imagens, vídeos e fontes")

    def test_arquivo_gerado(self):
        self.assertEqual(cobertura.motivo("package-lock.json"), "dados e arquivos gerados")
        self.assertEqual(cobertura.motivo("dados.jsonl"), "dados e arquivos gerados")

    def test_arquivo_comum_nao_tem_motivo(self):
        self.assertIsNone(cobertura.motivo("src/robo.py"))


class TestPrioridade(unittest.TestCase):
    def test_skill_md_vem_primeiro(self):
        self.assertEqual(cobertura.prioridade("SKILL.md"), 0)

    def test_codigo_vem_depois(self):
        self.assertEqual(cobertura.prioridade("src/robo.py"), 1)

    def test_resto_fica_por_ultimo(self):
        self.assertEqual(cobertura.prioridade("imagens/logo.png"), 2)


class TestAnotar(unittest.TestCase):
    def test_conta_e_limita_exemplos_a_tres(self):
        fora = {}
        for n in range(5):
            cobertura.anotar(fora, "documentação", "arquivo-%d.md" % n)
        contagem, exemplos = fora["documentação"]
        self.assertEqual(contagem, 5)
        self.assertEqual(len(exemplos), 3)
        self.assertEqual(exemplos, ["arquivo-0.md", "arquivo-1.md", "arquivo-2.md"])


if __name__ == "__main__":
    unittest.main()
