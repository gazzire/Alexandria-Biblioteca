import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import robo


class Falhas(unittest.TestCase):
    def test_motivo(self):
        self.assertIn("limite", robo.motivo_da_falha(subprocess.TimeoutExpired("x", 1)))
        erro = subprocess.CalledProcessError(1, "x", stderr=b"a\nOSError: sem espaco")
        self.assertEqual(robo.motivo_da_falha(erro), "OSError: sem espaco")

    def test_formatos_antigo_e_novo(self):
        with tempfile.TemporaryDirectory() as d:
            antes, robo.FALHAS = robo.FALHAS, Path(d) / "f.json"
            try:
                robo.FALHAS.write_text(json.dumps({"A": "2999-01-01", "B": {"data": "2999-01-01", "motivo": "m"}, "C": "2000-01-01"}))
                self.assertEqual(sorted(robo.falhas_recentes()), ["A", "B"])
            finally:
                robo.FALHAS = antes


class EngenhariaReversa(unittest.TestCase):
    def test_crack_e_trapaca_nao_entram(self):
        import robo

        def repo(texto):
            return {"full_name": "a/b", "description": texto, "topics": []}
        self.assertTrue(robo.permitido(repo("A disassembler"), "Engenharia Reversa"))
        self.assertFalse(robo.permitido(repo("Game cheat and license crack"), "Engenharia Reversa"))
        self.assertTrue(robo.permitido(repo("Game cheat"), "Skill"))
