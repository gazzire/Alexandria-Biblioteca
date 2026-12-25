"""Testes de contexto.py: separa o que o projeto FAZ do que só CITA, e calcula o peso/veredito."""
import types
import unittest

import contexto


def achado(id_, sev, texto="", caminho="src/arquivo.py", cap="arquivo", line=1, desc="motivo de exemplo"):
    return {"id": id_, "sev": sev, "cap": cap, "line": line, "text": texto, "path": caminho, "desc": desc}


class TestCitado(unittest.TestCase):
    def test_pasta_de_teste_e_so_citacao(self):
        f = achado("ORD", "alto", caminho="tests/caso.py")
        self.assertEqual(contexto.citado(f, {}), "teste, exemplo ou documentação")

    def test_arquivo_de_verdade_nao_e_filtrado_so_por_estar_em_uso(self):
        f = achado("ORD", "alto", caminho="src/robo.py")
        self.assertIsNone(contexto.citado(f, {}))

    def test_padrao_de_busca_nao_conta_como_uso(self):
        f = achado("APAGA", "alto", texto="re.compile(r'rm -rf')", caminho="src/filtro.py")
        self.assertEqual(contexto.citado(f, {}), "padrão de busca")

    def test_frase_de_proibicao_antes_do_trecho_perigoso(self):
        regra = types.SimpleNamespace(search=__import__("re").compile(r"apagar tudo").search)
        f = achado("APAGA", "alto", texto="nunca apagar tudo do disco", caminho="src/doc.py")
        self.assertEqual(contexto.citado(f, {"APAGA": regra}), "frase de proibição ou bloqueio")

    def test_skill_md_nao_e_filtrado_como_comentario(self):
        f = achado("ORD", "alto", texto="# apague o arquivo", caminho="SKILL.md")
        self.assertIsNone(contexto.citado(f, {}))


class TestPesar(unittest.TestCase):
    def test_forte_e_sempre_alto(self):
        self.assertEqual(contexto.pesar(achado("EXF", "alto")), "alto")

    def test_inv_alto_so_quando_e_ordem_ou_automatico(self):
        self.assertEqual(contexto.pesar(achado("INV", "alto", caminho="SKILL.md")), "alto")
        self.assertEqual(contexto.pesar(achado("INV", "alto", caminho="src/robo.py")), "medio")

    def test_seg_alto_so_quando_o_trecho_abre_o_segredo(self):
        self.assertEqual(contexto.pesar(achado("SEG", "alto", texto="open('/etc/shadow')")), "alto")
        self.assertEqual(contexto.pesar(achado("SEG", "alto", texto="SENHA = 'abc'")), "medio")

    def test_poder_sensivel_alto_so_em_ordem_ou_automatico(self):
        self.assertEqual(contexto.pesar(achado("APAGA", "alto", caminho="commands/limpa.md")), "alto")
        self.assertEqual(contexto.pesar(achado("APAGA", "alto", caminho="src/limpa.py")), "medio")


class TestAplicar(unittest.TestCase):
    def motor(self, regras):
        return types.SimpleNamespace(RULES=[(rid, None, None, None, r) for rid, r in regras.items()])

    def test_nenhum_achado_da_veredito_verde(self):
        saida, veredito = contexto.aplicar(self.motor({}), [])
        self.assertEqual((saida, veredito), ([], "VERDE"))

    def test_so_citacao_vira_amarelo_nao_vermelho(self):
        achados = [achado("ORD", "alto", caminho="tests/caso.py")]
        saida, veredito = contexto.aplicar(self.motor({}), achados)
        self.assertEqual(veredito, "AMARELO")
        self.assertIn("só citado", saida[0]["desc"])

    def test_uso_de_verdade_vira_vermelho(self):
        achados = [achado("EXF", "alto", caminho="src/robo.py")]
        _, veredito = contexto.aplicar(self.motor({}), achados)
        self.assertEqual(veredito, "VERMELHO")

    def test_fluxo_toxico_segredo_e_rede_no_mesmo_arquivo(self):
        achados = [
            achado("SEG", "alto", texto="open('/etc/shadow')", caminho="src/robo.py"),
            achado("ENV", "medio", caminho="src/robo.py", cap="rede"),
        ]
        saida, veredito = contexto.aplicar(self.motor({}), achados)
        self.assertEqual(veredito, "VERMELHO")
        self.assertTrue(any("Fluxo tóxico" in f["desc"] for f in saida))


if __name__ == "__main__":
    unittest.main()
