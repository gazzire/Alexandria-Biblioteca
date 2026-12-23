"""Confere as fichas e refaz o indice.csv. Uso: python conferir.py [--gravar]"""
import csv
import io
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CAMPOS = ("CODEX", "Categoria", "Status")
SEGREDO = re.compile(
    r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{24,}"
    r"|AIza[A-Za-z0-9_-]{35}|AKIA[A-Z0-9]{16}|gsk_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY")


def campo(texto, nome):
    achado = re.search(r"(?m)^- %s:[ \t]*(.*)$" % re.escape(nome), texto)
    return achado.group(1).strip() if achado else ""


def conferir(raiz=RAIZ):
    erros, linhas, vistos = [], [], {}
    for arquivo in sorted((raiz / "fichas").rglob("*.md")):
        nome = arquivo.relative_to(raiz).as_posix()
        texto = arquivo.read_text(encoding="utf-8", errors="replace")
        titulo = re.match(r"# (.+)", texto)
        codigo = campo(texto, "CODEX")
        if not titulo:
            erros.append(nome + ": a primeira linha precisa ser '# Titulo'")
        for c in CAMPOS:
            if not campo(texto, c):
                erros.append("%s: falta o campo '- %s:'" % (nome, c))
        if not re.fullmatch(r"[A-Z0-9]+-\d+", codigo) or not arquivo.name.startswith(codigo + "-"):
            erros.append("%s: o nome do arquivo precisa comecar com o codigo da ficha (%s)" % (nome, codigo))
        if codigo.startswith("FIN-"):
            erros.append(nome + ": ficha de Mercado financeiro nao entra aqui")
        if codigo in vistos:
            erros.append("%s: codigo %s ja usado em %s" % (nome, codigo, vistos[codigo]))
        vistos[codigo] = nome
        if SEGREDO.search(texto):
            erros.append(nome + ": parece conter senha ou chave; retire e troque a chave")
        linhas.append([codigo, titulo.group(1).strip() if titulo else "", campo(texto, "Categoria"),
                       campo(texto, "Status"), campo(texto, "Etiquetas"), campo(texto, "Licença"),
                       campo(texto, "Link"), campo(texto, "Data de entrada"), nome])
    return erros, sorted(linhas)


def principal():
    erros, linhas = conferir()
    for e in erros:
        print("ERRO " + e)
    if erros:
        return 1
    saida = io.StringIO()
    w = csv.writer(saida, lineterminator="\n")
    w.writerow(["codigo", "titulo", "categoria", "status", "etiquetas", "licenca", "link", "entrada", "arquivo"])
    w.writerows(linhas)
    if "--gravar" in sys.argv:
        (RAIZ / "indice.csv").write_text(saida.getvalue(), encoding="utf-8")
    print("%d fichas conferidas" % len(linhas))
    return 0


if __name__ == "__main__":
    sys.exit(principal())
