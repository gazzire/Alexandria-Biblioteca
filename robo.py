"""Robô diário: traz novidades do GitHub e reexamina o que mudou. Nada baixado é executado."""
import concurrent.futures
import datetime
import itertools
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import contexto
import porteiro
from conferir import SEGREDO, campo

RAIZ = porteiro.RAIZ
EXAMES_POR_DIA = 400  # teto; na prática quem manda é o tempo
REEXAMES_NA_FRENTE = 20  # o resto do lote fica para quem nunca foi examinado
NOVOS_POR_LISTA = 10
# Listas "awesome" mantidas pela comunidade: (repositório, categoria quando a descrição não deixa claro)
AWESOME = (("punkpeye/awesome-mcp-servers", "MCP"), ("ComposioHQ/awesome-claude-skills", "Skill"),
           ("hesreallyhim/awesome-claude-code", "Plugin"), ("e2b-dev/awesome-ai-agents", "Agente"))
CONSULTAS_DE_ESTRELAS = 300   # por execução; o resto fica para a próxima (limite da API)
MINIMO_AWESOME = 100
ESTRELAS = porteiro.RAIZ / "pareceres" / "_estrelas.json"  # o que já foi visto nas listas
CATEGORIAS = {"MCP": ("mcp", "MCP", "MCP"), "Skill": ("skill", "SKL", "Skill"),
              "Plugin": ("plugin", "PLG", "Plugin"), "Agente": ("agente", "AGT", "Agente")}
LIMITE_POR_EXAME = 120  # segundos
DIAS_SEM_REPETIR = 30   # quem estourou o limite não trava a fila de todo dia
LICENCAS_POR_DIA = 300  # fichas antigas sem licença, preenchidas aos poucos por execução
FALHAS = porteiro.RAIZ / "pareceres" / "_falhas.json"
MINUTOS_DA_RODADA = 25  # conta desde o início (buscas e fila incluídas); o passo morre em 32
REVERIFICAR = 300  # examinados conferidos por rodada: a fila não cresce junto com o acervo
# (pasta, prefixo, categoria, tema no GitHub, mínimo de estrelas)
LISTAS = (("mcp", "MCP", "MCP", "mcp-server", 100),
          ("skill", "SKL", "Skill", "claude-skills", 100),
          ("agente", "AGT", "Agente", "ai-agents", 500),
          ("reversa", "REV", "Engenharia Reversa", "reverse-engineering", 100))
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


def baixar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "robo-biblioteca"})
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def repositorio(nome):
    return json.loads(baixar("https://api.github.com/repos/" + nome))


def categoria_pelo_texto(r):
    """MCP, Skill, Plugin, Agente ou None, pelo nome, temas e descrição."""
    t = " ".join([r["full_name"], r.get("description") or ""] + (r.get("topics") or [])).lower()
    ia = re.search(r"claude|codex|gemini|\bai\b|\bllm|\bagent", t)
    if re.search(r"\bmcp\b|model context protocol", t):
        return "MCP"
    if re.search(r"skills?\b", t) and ia:
        return "Skill"
    if re.search(r"plugins?\b", t) and ia:
        return "Plugin"
    if re.search(r"\bagents?\b|\bagentic\b", t):
        return "Agente"
    return None


def serve(r):
    return not (r.get("fork") or r.get("archived") or "awesome" in r["full_name"].lower())


def nomes_em_alta(html):
    return re.findall(r'<h2 class="h3 lh-condensed">\s*<a[^>]*?href="/([\w.-]+/[\w.-]+)"', html)


def em_alta(conhecidos):
    """Repositórios em alta no GitHub (hoje e na semana) que sejam MCP, skill, plugin ou agente."""
    nomes = []
    for periodo in ("daily", "weekly"):
        nomes += nomes_em_alta(baixar("https://github.com/trending?since=" + periodo))
    print("Em alta: %d repositórios lidos" % len(set(nomes)))
    total = 0
    for nome in dict.fromkeys(nomes):
        if "https://github.com/" + nome.lower() in conhecidos:
            continue
        r = repositorio(nome)
        tipo = categoria_pelo_texto(r)
        if tipo and serve(r):
            total += gravar_ficha(r, CATEGORIAS[tipo], "em alta no GitHub", conhecidos)
    return total


def das_listas(conhecidos):
    """Das listas awesome, os projetos com mais estrelas que ainda não estão na biblioteca."""
    vistos = json.loads(ESTRELAS.read_text(encoding="utf-8")) if ESTRELAS.exists() else {}
    padrao = {}
    for lista, tipo in AWESOME:
        texto = baixar("https://raw.githubusercontent.com/%s/HEAD/README.md" % lista)
        for nome in re.findall(r"https://github\.com/([\w.-]+/[\w.-]+)", texto):
            nome = re.sub(r"\.git$", "", nome.rstrip(".")).lower()
            if "awesome" not in nome and not nome.startswith(("sponsors/", "topics/", "apps/")):
                padrao.setdefault(nome, tipo)
    fora = [n for n in padrao if n not in vistos and "https://github.com/" + n not in conhecidos]
    for nome in fora[:CONSULTAS_DE_ESTRELAS]:
        try:
            vistos[nome] = repositorio(nome)["stargazers_count"]
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):  # limite da API: continua na próxima execução
                break
            vistos[nome] = 0
    ESTRELAS.parent.mkdir(exist_ok=True)
    ESTRELAS.write_text(json.dumps(vistos, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    print("Listas: %d links, %d ainda sem contar estrelas" % (len(padrao), len([n for n in fora if n not in vistos])))
    total = 0
    melhores = sorted((n for n in padrao if vistos.get(n, 0) >= MINIMO_AWESOME
                       and "https://github.com/" + n not in conhecidos), key=lambda n: -vistos[n])
    for nome in melhores:
        if total >= NOVOS_POR_LISTA:
            break
        try:
            r = repositorio(nome)
        except urllib.error.HTTPError:
            continue
        if serve(r) and gravar_ficha(r, CATEGORIAS[categoria_pelo_texto(r) or padrao[nome]], "lista awesome", conhecidos):
            total += 1
        else:
            vistos[nome] = 0  # não entra: não consultar de novo
    ESTRELAS.write_text(json.dumps(vistos, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    return total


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
    for org, empresa in porteiro.DESTAQUES.items():
        extensoes = org == "gemini-cli-extensions"  # tudo ali é extensão (plugin) do Gemini
        for termo in ("",) if extensoes else ("plugin", "skills", "mcp"):
            filtro = " %s in:name" % termo if termo else ""
            for r in buscar_github("org:%s%s fork:false archived:false" % (org, filtro)):
                if extensoes:
                    lista = CATEGORIAS["Plugin"]
                elif empresa == "Google":  # o Google tem plugins de todo tipo: só os de IA
                    tipo = categoria_pelo_texto(r)
                    lista = tipo and serve(r) and (categoria_oficial(r["full_name"]) or CATEGORIAS[tipo])
                else:
                    lista = categoria_oficial(r["full_name"])
                if lista and gravar_ficha(r, lista, "empresa " + org, conhecidos):
                    total += 1
            time.sleep(3)  # a busca do GitHub aceita poucas consultas por minuto
    return total


# engenharia reversa: crack, trapaça em jogo, ataque e afins não entram
PROIBIDO_REVERSA = re.compile(r"crack|keygen|cheat|aimbot|wallhack|game.?hack|bypass|stealer|jailbreak|leaked|unlock|inject|malware.?(sample|source|collection)|exploit|hacking|rootkit|spoof|license.?(patch|activat)|activator|pirat|scrap|deobfuscat.*license|gpt4free|decrypt|leaked|system.?prompts?|free.?api|web2api|copilot-api|gemini.?api|open-?claude|claude.?code.*source|clone|reverse.?engineered.?api|unofficial")


def permitido(r, categoria):
    if categoria != "Engenharia Reversa":
        return True
    texto = " ".join([r["full_name"], r.get("description") or ""] + (r.get("topics") or [])).lower()
    return not PROIBIDO_REVERSA.search(texto)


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
            if not permitido(r, categoria):
                continue
            novos += gravar_ficha(r, (pasta, prefixo, categoria), "tema " + tema, conhecidos)
        total += novos
    return total


def fila():
    """Primeiro os já examinados que mudaram; depois os nunca examinados, por estrelas."""
    examinados, novos = [], []
    for t in porteiro.fichas():
        item = (int(campo(t, "Estrelas") or 0), campo(t, "CODEX"), campo(t, "Link"))
        (examinados if porteiro.historico(item[1]) else novos).append(item)

    amostra = set(random.sample(range(len(examinados)), min(REVERIFICAR, len(examinados))))

    def mudou(item):
        if porteiro.historico(item[1])[-1].get("filtro") != contexto.VERSAO:
            return True
        if item not in sorteados:
            return False
        try:
            commit = porteiro.versao_atual(item[2])
        except (subprocess.SubprocessError, OSError, IndexError):
            return None
        return commit != porteiro.historico(item[1])[-1]["commit"]

    sorteados = {examinados[n] for n in amostra}
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        mudaram = [i for i, m in zip(examinados, ex.map(mudou, examinados)) if m]
    def ordem(item):  # destacadas primeiro, depois por estrelas
        return (not porteiro.destaque(item[2]), -item[0], item[1])

    mudaram.sort(key=ordem)
    # filtro novo: os vermelhos antigos são refeitos antes de tudo, para sair logo o alarme errado
    def antigo_vermelho(i):
        u = porteiro.historico(i[1])[-1]
        return u["veredito"] == "VERMELHO" and u.get("filtro") != contexto.VERSAO
    urgentes = [i for i in mudaram if antigo_vermelho(i)]
    mudaram = [i for i in mudaram if not antigo_vermelho(i)]
    novos.sort(key=ordem)
    return urgentes + mudaram[:REEXAMES_NA_FRENTE] + novos + mudaram[REEXAMES_NA_FRENTE:]


PODE_SOBRAR = 30  # um ou outro que sempre falha não pode travar a busca para sempre


def falta_terminar():
    """Quantas fichas ainda esperam o filtro atual ou, se vermelhas, os três leitores."""
    n = 0
    for t in porteiro.fichas():
        passado = porteiro.historico(campo(t, "CODEX"))
        if passado and (passado[-1].get("filtro") != contexto.VERSAO
                        or (passado[-1]["veredito"] == "VERMELHO" and "leitura" not in passado[-1])):
            n += 1
    return n


def preencher_licencas(limite=LICENCAS_POR_DIA):
    """Fichas antigas sem Licença (criadas antes de gravar_ficha trazer esse dado):
    consulta o GitHub e preenche aos poucos, para não estourar o tempo nem o limite da API."""
    alvos = []
    for arq in (RAIZ / "fichas").rglob("*.md"):
        t = arq.read_text(encoding="utf-8")
        if re.search(r"^- Licença: *$", t, re.M):
            m = re.search(r"^- Link: https://github\.com/([\w.-]+)/([\w.-]+)\s*$", t, re.M)
            if m:
                alvos.append((arq, m.group(1), m.group(2)))
    alvos = alvos[:limite]

    def pegar(item):
        arq, o, r = item
        try:
            spdx = (repositorio("%s/%s" % (o, r)).get("license") or {}).get("spdx_id")
        except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError):
            spdx = None
        return arq, spdx

    feitas = 0
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        for arq, spdx in ex.map(pegar, alvos):
            if spdx and spdx != "NOASSERTION":
                texto = arq.read_text(encoding="utf-8")
                arq.write_text(re.sub(r"^- Licença: *$", "- Licença: " + spdx, texto, count=1, flags=re.M),
                                encoding="utf-8")
                feitas += 1
    return feitas


def termometro():
    """Grava quantos itens já foram examinados pelo Atalaia, para o selo do README."""
    total = examinados = 0
    for arq in (RAIZ / "fichas").rglob("*.md"):
        total += 1
        codigo = campo(arq.read_text(encoding="utf-8"), "CODEX")
        if (RAIZ / "pareceres" / (codigo + ".json")).exists():
            examinados += 1
    pct = round(100 * examinados / total) if total else 0
    cor = "brightgreen" if pct >= 80 else "yellow" if pct >= 40 else "red"
    selo = {"schemaVersion": 1, "label": "Atalaia examinou", "color": cor,
            "message": "%d%% (%d/%d)" % (pct, examinados, total)}
    destino = RAIZ / ".github" / "badges" / "progresso.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(selo, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return pct, examinados, total


def falhas_recentes():
    todas = json.loads(FALHAS.read_text(encoding="utf-8")) if FALHAS.exists() else {}
    corte = str(datetime.date.today() - datetime.timedelta(days=DIAS_SEM_REPETIR))
    # formato antigo: só a data; novo: {"data", "motivo"}
    return {c: v for c, v in todas.items() if (v["data"] if isinstance(v, dict) else v) >= corte}


def motivo_da_falha(erro):
    """Frase curta que explica por que o exame não saiu."""
    if isinstance(erro, subprocess.TimeoutExpired):
        return "passou do limite de %d s" % LIMITE_POR_EXAME
    linhas = (getattr(erro, "stderr", None) or b"").decode("utf-8", "replace").strip().splitlines()
    texto = linhas[-1][:200] if linhas else "saiu com erro sem mensagem"
    return "erro (mensagem omitida: parecia conter chave)" if SEGREDO.search(texto) else texto


def gravar_falhas(falhas):
    FALHAS.parent.mkdir(exist_ok=True)
    FALHAS.write_text(json.dumps(falhas, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def principal():
    fim = time.monotonic() + MINUTOS_DA_RODADA * 60

    def conhecidos():
        return {campo(t, "Link").lower() for t in porteiro.fichas()}

    # cada fonte por si: se uma falhar, as outras continuam
    faltam = falta_terminar()
    if faltam > PODE_SOBRAR:
        print("entrada pausada: faltam %d fichas; a busca volta sozinha quando terminar" % faltam)
    else:
        for fonte, buscar in (("empresas", oficiais), ("em alta", lambda: em_alta(conhecidos())),
                              ("listas", lambda: das_listas(conhecidos())), ("mais estrelas", novidades)):
            try:
                print("%s: %d fichas novas" % (fonte, buscar()))
            except OSError as e:
                print("Busca (%s) falhou: %s" % (fonte, e))
    try:
        print("licenças: %d preenchidas" % preencher_licencas())
    except OSError as e:
        print("Preencher licenças falhou: %s" % e)
    falhas = falhas_recentes()
    pendentes = iter([i for i in fila() if i[1] not in falhas])
    feitos = tentados = 0

    def examinar(item):
        _, codigo, link = item
        try:  # processo separado, para um projeto problemático não travar o robô
            subprocess.run([sys.executable, str(RAIZ / "robo.py"), "--examinar", codigo, link],
                           check=True, timeout=LIMITE_POR_EXAME, capture_output=True)
            return codigo, None
        except subprocess.SubprocessError as e:
            return codigo, motivo_da_falha(e)

    # em paralelo, um por núcleo: mesmos minutos do GitHub, mais exames
    nucleos = os.cpu_count() or 2
    with concurrent.futures.ThreadPoolExecutor(nucleos) as ex:
        while feitos < EXAMES_POR_DIA and time.monotonic() < fim:
            lote = list(itertools.islice(pendentes, min(nucleos, EXAMES_POR_DIA - feitos)))
            if not lote:
                break
            for codigo, motivo in ex.map(examinar, lote):
                tentados += 1
                if motivo is None:
                    feitos += 1
                else:
                    print("Não examinado: %s (%s)" % (codigo, motivo))
                    falhas[codigo] = {"data": str(datetime.date.today()), "motivo": motivo}
                    gravar_falhas(falhas)
    gravar_falhas(falhas)
    print("%d exames, %d falhas" % (feitos, tentados - feitos))
    pct, exam, tot = termometro()  # depois dos exames, para o número não sair atrasado
    print("termometro: %d%% examinado (%d/%d)" % (pct, exam, tot))
    resumo = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumo:
        with open(resumo, "a", encoding="utf-8") as f:
            f.write("Exames: %d. Falhas: %d. Total examinado: %d de %d (%d%%).\n" % (feitos, tentados - feitos, exam, tot, pct))
    if exam < tot - len(falhas) and not feitos:
        sys.exit("ALERTA: há itens pendentes e nenhum exame foi feito nesta rodada")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--examinar"]:
        porteiro.examinar(sys.argv[2], sys.argv[3], porteiro.versao_atual(sys.argv[3]))
    else:
        porteiro.motor()
        principal()
