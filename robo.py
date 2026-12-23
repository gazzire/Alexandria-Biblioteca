"""Robô diário: traz novidades do GitHub e reexamina o que mudou. Nada baixado é executado."""
import concurrent.futures
import datetime
import itertools
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import contexto
import porteiro
from conferir import SEGREDO, campo

RAIZ = porteiro.RAIZ
EXAMES_POR_DIA = 200  # teto; na prática quem manda é o tempo
REEXAMES_NA_FRENTE = 20  # o resto do lote fica para quem nunca foi examinado
NOVOS_POR_LISTA = 10
LIMITE_POR_EXAME = 120  # segundos
DIAS_SEM_REPETIR = 30   # quem estourou o limite não trava a fila de todo dia
FALHAS = porteiro.RAIZ / "pareceres" / "_falhas.json"
MINUTOS_DE_EXAME = 18  # o job morre em 30: parar antes para gravar o que já foi feito
# (pasta, prefixo, categoria, tema no GitHub, mínimo de estrelas)
LISTAS = (("mcp", "MCP", "MCP", "mcp-server", 100),
          ("skill", "SKL", "Skill", "claude-skills", 100),
          ("agente", "AGT", "Agente", "ai-agents", 500))
FINANCEIRO = re.compile(r"trading|stock market|crypto|quant(itative)? (trad|financ)|forex|invest", re.I)


def linha(texto):
    return " ".join((texto or "").split())


def buscar_github(q):
    req = urllib.request.Request(
        "https://api.github.com/search/repositories?per_page=100&sort=stars&q=" + urllib.parse.quote(q),
        headers={"User-Agent": "robo-biblioteca", "Accept": "application/vnd.github+json"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["items"]


def procurar(tema, estrelas):
    ontem = datetime.date.today() - datetime.timedelta(days=2)
    return buscar_github("topic:%s stars:>=%d pushed:>=%s fork:false archived:false" % (tema, estrelas, ontem))


def categoria_oficial(nome):
    curto = nome.split("/")[-1].lower()
    for pedaco, lista in (("plugin", ("plugin", "PLG", "Plugin")), ("skill", ("skill", "SKL", "Skill")),
                          ("mcp", ("mcp", "MCP", "MCP"))):
        if pedaco in curto:
            return lista
    return None


def oficiais():
    """Todo repositório de plugin, skill ou MCP das empresas destacadas, sem mínimo de estrelas."""
    conhecidos = {campo(t, "Link").lower() for t in porteiro.fichas()}
    total = 0
    for org in porteiro.DESTAQUES:
        for termo in ("plugin", "skills", "mcp"):
            for r in buscar_github("org:%s %s in:name fork:false archived:false" % (org, termo)):
                lista = categoria_oficial(r["full_name"])
                if lista and gravar_ficha(r, lista, "empresa " + org, conhecidos):
                    total += 1
    return total


def gravar_ficha(r, lista, origem, conhecidos):
    """Cria a ficha se for nova, tiver descrição e não for do mercado financeiro."""
    pasta, prefixo, categoria = lista
    nome, link, desc = r["full_name"], r["html_url"], linha(r["description"])
    if link.lower() in conhecidos or not desc or FINANCEIRO.search(nome + " " + desc) or SEGREDO.search(desc):
        return False
    destino = RAIZ / "fichas" / pasta
    destino.mkdir(parents=True, exist_ok=True)
    numero = max((int(a.name.split("-")[1]) for a in destino.glob("*.md")), default=0) + 1
    codigo = "%s-%04d" % (prefixo, numero)
    slug = re.sub(r"[^a-z0-9]+", "-", nome.lower()).strip("-")[:80]
    (destino / ("%s-%s.md" % (codigo, slug))).write_text(
        "# %s\n\n- CODEX: %s\n- Categoria: %s\n- Status: SÓ CATÁLOGO\n- Etiquetas: %s, tradução pendente\n"
        "- Data de entrada: %s\n- Origem: robô (%s)\n- Link: %s\n- Licença: %s\n"
        "- Estrelas: %d\n- Cópias: %d\n- Atualizado em: %s\n\n## O que faz\n\n%s\n"
        % (nome, codigo, categoria, categoria.lower(), datetime.date.today(), origem, link,
           (r.get("license") or {}).get("spdx_id") or "", r["stargazers_count"], r["forks_count"],
           r["pushed_at"][:10], desc), encoding="utf-8")
    conhecidos.add(link.lower())
    return True


def novidades():
    conhecidos = {campo(t, "Link").lower() for t in porteiro.fichas()}
    total = 0
    for pasta, prefixo, categoria, tema, estrelas in LISTAS:
        novos = 0
        for r in procurar(tema, estrelas):
            if novos >= NOVOS_POR_LISTA:
                break
            novos += gravar_ficha(r, (pasta, prefixo, categoria), "tema " + tema, conhecidos)
        total += novos
    return total


def fila():
    """Primeiro os já examinados que mudaram; depois os nunca examinados, por estrelas."""
    examinados, novos = [], []
    for t in porteiro.fichas():
        item = (int(campo(t, "Estrelas") or 0), campo(t, "CODEX"), campo(t, "Link"))
        (examinados if porteiro.historico(item[1]) else novos).append(item)

    def mudou(item):
        if porteiro.historico(item[1])[-1].get("filtro") != contexto.VERSAO:
            return True
        try:
            commit = porteiro.versao_atual(item[2])
        except (subprocess.SubprocessError, OSError, IndexError):
            return None
        return commit != porteiro.historico(item[1])[-1]["commit"]

    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        mudaram = [i for i, m in zip(examinados, ex.map(mudou, examinados)) if m]
    def ordem(item):  # destacadas primeiro, depois por estrelas
        return (not porteiro.destaque(item[2]), -item[0], item[1])

    mudaram.sort(key=ordem)
    novos.sort(key=ordem)
    return mudaram[:REEXAMES_NA_FRENTE] + novos + mudaram[REEXAMES_NA_FRENTE:]


def falhas_recentes():
    todas = json.loads(FALHAS.read_text(encoding="utf-8")) if FALHAS.exists() else {}
    corte = str(datetime.date.today() - datetime.timedelta(days=DIAS_SEM_REPETIR))
    return {c: d for c, d in todas.items() if d >= corte}


def principal():
    try:
        print("%d fichas novas" % (oficiais() + novidades()))
    except OSError as e:
        print("Busca no GitHub falhou: %s" % e)
    feitos, fim = 0, time.monotonic() + MINUTOS_DE_EXAME * 60
    falhas = falhas_recentes()
    pendentes = iter([i for i in fila() if i[1] not in falhas])
    feitos, fim = 0, time.monotonic() + MINUTOS_DE_EXAME * 60

    def examinar(item):
        _, codigo, link = item
        try:  # processo separado, para um projeto problemático não travar o robô
            subprocess.run([sys.executable, str(RAIZ / "robo.py"), "--examinar", codigo, link],
                           check=True, timeout=LIMITE_POR_EXAME, capture_output=True)
            return codigo, True
        except subprocess.SubprocessError:
            return codigo, False

    # em paralelo, um por núcleo: mesmos minutos do GitHub, mais exames
    nucleos = os.cpu_count() or 2
    with concurrent.futures.ThreadPoolExecutor(nucleos) as ex:
        while feitos < EXAMES_POR_DIA and time.monotonic() < fim:
            lote = list(itertools.islice(pendentes, min(nucleos, EXAMES_POR_DIA - feitos)))
            if not lote:
                break
            for codigo, ok in ex.map(examinar, lote):
                if ok:
                    feitos += 1
                else:
                    print("Não examinado: " + codigo)
                    falhas[codigo] = str(datetime.date.today())
    FALHAS.parent.mkdir(exist_ok=True)
    FALHAS.write_text(json.dumps(falhas, indent=1) + "\n", encoding="utf-8")
    print("%d exames" % feitos)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--examinar"]:
        porteiro.examinar(sys.argv[2], sys.argv[3], porteiro.versao_atual(sys.argv[3]))
    else:
        porteiro.motor()
        principal()
