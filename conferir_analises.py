"""Confere as análises externas em analises/: formato e se cada prova existe no commit informado.

Uso: python conferir_analises.py [--gravar]   (nada baixado é executado; não usa IA)
"""
import io
import json
import re
import sys
import urllib.request
import zipfile

import porteiro
from conferir import SEGREDO

PASTA = porteiro.RAIZ / "analises"
VEREDITOS = ("VERDE", "AMARELO", "VERMELHO")


def limpo(texto):
    """Ignora espaços, quebras de linha e vírgula antes de fechar: o mesmo código escrito em várias linhas confere."""
    return re.sub(r",(?=[)\]}])", "", "".join(str(texto).split()))


def formato(a, nome):
    erros = []
    ficha = porteiro.achar(str(a.get("codigo", "")))
    if a.get("codigo") != nome or not ficha:
        erros.append("código não bate com o arquivo ou não existe")
    if not re.fullmatch(r"[0-9a-f]{40}", str(a.get("commit", ""))):
        erros.append("commit incompleto")
    if a.get("veredito") not in VEREDITOS:
        erros.append("veredito inválido")
    if not isinstance(a.get("riscos"), list) or not isinstance(a.get("leitura"), dict):
        erros.append("faltam riscos ou leitura")
    elif any(not all(k in r for k in ("peso", "tipo", "arquivo", "linha", "trecho")) for r in a["riscos"]):
        erros.append("risco sem prova completa")
    if SEGREDO.search(json.dumps(a)):
        erros.append("contém chave ou senha")
    return erros, ficha


def provas(a, link):
    """Marca cada risco: 'confere' só se o trecho está na linha citada (folga de poucas linhas)."""
    url = "%s/zip/%s" % (link.replace("github.com", "codeload.github.com").rstrip("/"), a["commit"])
    req = urllib.request.Request(url, headers={"User-Agent": "alexandria"})
    with urllib.request.urlopen(req, timeout=300) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read(400_000_000)))
    nomes = {n.split("/", 1)[-1]: n for n in z.namelist() if not n.endswith("/")}
    for risco in a["riscos"]:
        nome = nomes.get(str(risco["arquivo"]))
        if not nome:
            risco["prova"] = "arquivo não existe"
            continue
        linhas = z.read(nome).decode("utf-8", "replace").split("\n")
        alvo, n = limpo(risco["trecho"]), int(risco["linha"] or 0)
        if alvo and alvo in limpo("\n".join(linhas[max(0, n - 4):n + 8])):
            risco["prova"] = "confere"
        elif alvo and alvo in limpo("\n".join(linhas)):
            risco["prova"] = "linha errada"
        else:
            risco["prova"] = "trecho não encontrado"
    return len(nomes)


if __name__ == "__main__":
    falhou = False
    for arquivo in sorted(PASTA.glob("*.json")):
        a = json.loads(arquivo.read_text(encoding="utf-8"))
        erros, ficha = formato(a, arquivo.stem)
        if erros:
            falhou = True
            print(arquivo.stem, "REPROVADA:", "; ".join(erros))
            continue
        try:
            total = provas(a, porteiro.campo(ficha, "Link"))
        except Exception as e:
            falhou = True
            print(arquivo.stem, "não conferida:", type(e).__name__)
            continue
        ok = sum(r["prova"] == "confere" for r in a["riscos"])
        outros = [r["prova"] for r in a["riscos"] if r["prova"] != "confere"]
        a["conferencia"] = {"confere": ok, "total": len(a["riscos"])}
        print("%s provas %d/%d | arquivos %s declarado, %d real %s" % (
            arquivo.stem, ok, len(a["riscos"]), a["leitura"].get("arquivos_total"), total,
            sorted(set(outros)) if outros else ""))
        if "--gravar" in sys.argv:
            arquivo.write_text(json.dumps(a, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    sys.exit(1 if falhou else 0)
