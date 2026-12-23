"""Prova do filtro. Uso: python prova.py <pasta do cisco-ai-defense/skill-scanner>

Falha se algum exemplo perigoso vermelho perder o vermelho.
"""
import collections
import sys
from pathlib import Path

import contexto
import porteiro

SEGUROS = ("/safe/", "/safe-skills")

if __name__ == "__main__":
    motor, raiz = porteiro.motor(), Path(sys.argv[1]) / "evals"
    contagem, cairam = collections.Counter(), []
    for skill in sorted(raiz.rglob("SKILL.md")):
        nome = skill.parent.relative_to(raiz).as_posix()
        _, achados, antes = motor.examine(str(skill.parent))
        _, depois = contexto.aplicar(motor, achados)
        tipo = "seguro" if any(s in "/" + nome + "/" for s in SEGUROS) else "perigoso"
        contagem[(tipo, antes, depois)] += 1
        if tipo == "perigoso" and antes == "VERMELHO" and depois != antes:
            cairam.append(nome)
    for (tipo, antes, depois), n in sorted(contagem.items()):
        print("%-8s %-8s -> %-8s %d" % (tipo, antes, depois, n))
    sys.exit("REPROVADO: perderam o vermelho: %s" % cairam if cairam else 0)
