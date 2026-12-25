"""Testes de conferir.py: valida as fichas e monta as linhas do índice."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import conferir


def ficha(raiz, pasta, nome_arquivo, texto):
    destino = Path(raiz) / "fichas" / pasta
    destino.mkdir(parents=True, exist_ok=True)
    (destino / nome_arquivo).write_text(texto, encoding="utf-8")


BASE = ("# dono/projeto\n\n- CODEX: MCP-0001\n- Categoria: MCP\n- Status: SÓ CATÁLOGO\n"
        "- Link: https://github.com/dono/projeto\n- Licença: MIT\n\n## O que faz\n\nExemplo.\n")


class TestConferir(unittest.TestCase):
    def test_ficha_valida_nao_da_erro(self):
        with TemporaryDirectory() as tmp:
            ficha(tmp, "mcp", "MCP-0001-dono-projeto.md", BASE)
            erros, linhas = conferir.conferir(Path(tmp))
            self.assertEqual(erros, [])
            self.assertEqual(len(linhas), 1)
            self.assertEqual(linhas[0][0], "MCP-0001")  # codigo
            self.assertEqual(linhas[0][5], "MIT")        # licenca

    def test_falta_campo_obrigatorio(self):
        texto = BASE.replace("- Categoria: MCP\n", "")
        with TemporaryDirectory() as tmp:
            ficha(tmp, "mcp", "MCP-0001-dono-projeto.md", texto)
            erros, _ = conferir.conferir(Path(tmp))
            self.assertTrue(any("Categoria" in e for e in erros))

    def test_nome_do_arquivo_sem_o_codigo(self):
        with TemporaryDirectory() as tmp:
            ficha(tmp, "mcp", "qualquer-nome.md", BASE)
            erros, _ = conferir.conferir(Path(tmp))
            self.assertTrue(any("nome do arquivo" in e for e in erros))

    def test_codigo_duplicado(self):
        with TemporaryDirectory() as tmp:
            ficha(tmp, "mcp", "MCP-0001-a.md", BASE)
            ficha(tmp, "mcp", "MCP-0001-b.md", BASE.replace("dono/projeto", "dono/outro"))
            erros, _ = conferir.conferir(Path(tmp))
            self.assertTrue(any("ja usado" in e for e in erros))

    def test_ficha_de_mercado_financeiro_e_recusada(self):
        texto = BASE.replace("CODEX: MCP-0001", "CODEX: FIN-0001")
        with TemporaryDirectory() as tmp:
            ficha(tmp, "mcp", "FIN-0001-a.md", texto)
            erros, _ = conferir.conferir(Path(tmp))
            self.assertTrue(any("Mercado financeiro" in e for e in erros))

    def test_chave_no_texto_e_barrada(self):
        texto = BASE + "\nghp_" + "a" * 36 + "\n"
        with TemporaryDirectory() as tmp:
            ficha(tmp, "mcp", "MCP-0001-a.md", texto)
            erros, _ = conferir.conferir(Path(tmp))
            self.assertTrue(any("senha ou chave" in e for e in erros))


if __name__ == "__main__":
    unittest.main()
