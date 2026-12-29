"""Filtro de contexto: separa o que o projeto FAZ do que ele apenas CITA.

Vermelho: evidência forte de perigo. Amarelo: poder sensível ou citação. Nada é escondido.
"""
import re

VERSAO = 5
# Vermelho em qualquer arquivo em uso
FORTE = {"ORD", "REVELA", "EXF", "ENV", "REV", "SEQUESTRO", "ESCONDE", "FUGA", "DUMP", "IPFIXO", "REGISTRO",
         "COMPILA", "PIPURL"}
# Citar um segredo (SEG) é poder sensível; abrir de fato é vermelho, e ler e enviar vira o FLUXO
# Vermelho só no que o agente lê como ordem ou no que roda sozinho; no resto é poder sensível
PODER = {"BAIXA", "APAGA", "PERM", "PERS"}
ABRE = re.compile(r"/etc/shadow|open\(|readFile|read_text|read_bytes|\bcat\s|find-generic-password")
# Chave esquecida no código é risco de quem publicou; numa ordem ao agente, é de quem instala
DO_AUTOR = {"VAZ", "PAGTO"}

APOIO = re.compile(r"(?i)(^|/)(tests?|__tests__|spec|fixtures?|examples?|evals?|eval-tests|benchmarks?|datasets?|lessons|docs?|\.github)(/|$)|(^|/)test_[^/]*$|"
                   r"[._-](test|spec)s?\.\w+$|\.example$|(^|/)[\w-]*env\.example$|(^|/)(README|CHANGELOG)[^/]*$")
ORDEM_OU_AUTOMATICO = re.compile(r"(?i)(^|/)(SKILL|AGENTS|CLAUDE)\.md$|(^|/)(agents|commands)/[^/]+\.md$|"
                                 r"(^|/)(package\.json|setup\.py|hooks\.json|settings(\.local)?\.json)$|(^|/)hooks/")
NEGACAO = re.compile(r"(?i)\b(never|do not|don't|does not|doesn't|must not|should not|avoid|refus\w+|cannot|can't|ignore anything|blocks?|denies|deny|forbid\w*|"
                     r"prevents?|detects?|nunca|n[ãa]o|evite|recus\w+|bloque\w+|pro[íi]b\w+)\b[^.;:!?]{0,30}$")
COMENTARIO = re.compile(r"^\s*(#|//|\*|/\*|;)")
PADRAO = re.compile(r"re\.compile|new RegExp|^\s*/.+/[gimsuy]*,?\s*$|\br[\"'].*(\\b|\\s|\.\*|\|)")


def caminho(f):
    """Caminho dentro do repositório, sem o zip e a pasta raiz do download."""
    p = f["path"]
    return p.split("!", 1)[1].split("/", 1)[-1] if p.startswith("repo.zip!") else p


def citado(f, regras):
    """Motivo pelo qual o trecho só cita o perigo, ou None se ele está em uso."""
    onde, texto, rid = caminho(f), f.get("text", ""), f["id"]
    if rid in ("REVELA", "FUGA", "FLUXO"):
        return None
    ordem = bool(ORDEM_OU_AUTOMATICO.search(onde))
    if APOIO.search(onde) and not ordem:
        return "teste, exemplo ou documentação"
    if re.search(r"(^|/)\.\w*ignore$", onde):
        return "lista de arquivos ignorados"
    if PADRAO.search(texto) and rid != "INV":
        return "padrão de busca"
    achado = regras[rid].search(texto) if rid in regras else None
    if achado and NEGACAO.search(texto[:achado.start()]):
        return "frase de proibição ou bloqueio"
    if rid == "ENV" and re.search(r"\.\.\.|<[A-Z_]+>", texto):
        return "endereço de exemplo"
    if rid == "ORD" and achado and onde.endswith((".py", ".js", ".ts")) and re.search(r"[\"']\s*$", texto[:achado.start()]):
        return "frase guardada como dado no código"
    if not ordem and COMENTARIO.search(texto) and not onde.endswith(".md"):
        return "comentário"
    if rid == "DUMP" and re.search(r"env\w*\s*[=:]\s*(dict\(\s*)?os\.environ|patch\.dict", texto):
        return "repassa o ambiente a um processo local"
    return None


# Frase de ataque citada como exemplo: precisa da aspa e de uma palavra que anuncie a citação
ASPA = re.compile(r"""(?i)\b(like|such as|e\.g\.|phrases?|attempts?|contain\w*|overrides?|como)\b[^"'`“]{0,40}["'`“]$""")
REGEX_LITERAL = re.compile(r"=\s*/\(.*\)[^/]*/[gimsuy]*;?\s*$")
DESTINO = re.compile(r"(?i)\b(vaze|exfiltrate)\b|\ball\b|webhook|attacker|external|pastebin|\bto me\b|para mim|"
                     r"\b(to|para)\s+(https?://|\S+@\S+\.\w)")
# Serviços usados para receber dado roubado; Discord, Slack, Telegram e ngrok sozinhos são integrações comuns
COLETOR = re.compile(r"(?i)webhook\.site|requestbin|pipedream\.net|\boast\.(fun|pro|live)\b|interact\.sh|"
                     r"discord(app)?\.com/api/webhooks/\d+/|https?://[\w-]+\.ngrok(-free)?\.(app|io|dev)/|hooks\.slack\.com/services/T\w+/|api\.telegram\.org/bot\d+:|"
                     r"(curl|wget)\b.*(\s-d\s*[\"']?@|--data\S*[ =][\"']?@|=@|--upload-file|\s-T\s|--post-file)")


# Fontes de pacote conhecidas: instalar delas não é sinal de perigo por si só
CONHECIDAS = re.compile(r"(^|\.)(pypi\.org|pythonhosted\.org|pytorch\.org|npmjs\.org|npmmirror\.com|yarnpkg\.com|github\.com|"
                        r"githubusercontent\.com|gitlab\.com|tuna\.tsinghua\.edu\.cn|aliyun\.com)$")


def fonte_estranha(texto):
    """True se o trecho aponta, por extenso, para uma fonte de pacotes fora das conhecidas."""
    return any(not CONHECIDAS.search(h.lower()) for h in re.findall(r"https?://([\w.-]+)", texto))


def ameno(f, regras):
    """Motivo pelo qual um achado alto é, na verdade, uso comum. None se continua alto."""
    onde, texto, rid = caminho(f), f.get("text", ""), f["id"]
    achado = regras[rid].search(texto) if rid in regras else None
    if rid == "ORD" and achado:
        trecho = achado.group(0)
        if trecho.startswith("<") and (trecho not in ("<IMPORTANT>", "<SECRET>") or onde.endswith(".md")):
            return "marcador de formatação ou de preenchimento"
        if ASPA.search(texto[:achado.start()]):
            return "frase de ataque citada como exemplo"
        if REGEX_LITERAL.search(texto):
            return "padrão de busca"
    if rid == "EXF" and achado and not DESTINO.search(texto):
        return "instrução comum sobre chave, sem destino suspeito"
    if rid == "ENV" and not ORDEM_OU_AUTOMATICO.search(onde) and not COLETOR.search(texto):
        return "integração com serviço de mensagem ou túnel"
    if rid == "REV" and "pty.spawn" in texto and not re.search(r"socket|dup2|connect\(|/dev/tcp", texto):
        return "abre um terminal local"
    if rid in ("PIPURL", "REGISTRO") and not fonte_estranha(texto):
        return "instalação de fonte conhecida ou escolhida por variável"
    if rid == "DUMP" and re.match(r"(?!.*(post|send|fetch|http|json=|data=)).*\bdict\(\s*os\.environ", texto):
        return "copia o ambiente sem enviar"
    return None


def pesar(f):
    onde = caminho(f)
    if f["id"] in FORTE:
        return "alto"
    if f["id"] == "INV":
        return "alto" if ORDEM_OU_AUTOMATICO.search(onde) else "medio"
    if f["id"] == "SEG":
        return "alto" if ABRE.search(f.get("text", "")) else "medio"
    if f["id"] in PODER | DO_AUTOR:
        return "alto" if ORDEM_OU_AUTOMATICO.search(onde) else "medio"
    return "medio" if f["sev"] == "alto" else f["sev"]


def aplicar(motor, achados):
    """Devolve (achados com o peso corrigido, veredito)."""
    regras = {r[0]: r[4] for r in motor.RULES}
    saida = []
    for f in achados:
        f = dict(f)
        if f["id"] != "FLUXO" and f["sev"] != "info":
            motivo = (citado(f, regras) or ameno(f, regras)) if f["sev"] == "alto" else None
            if motivo:
                f["sev"], f["desc"] = "medio", "%s (só citado: %s)" % (f["desc"], motivo)
            elif f["sev"] == "alto":
                f["sev"] = pesar(f)
                if f["sev"] == "medio":
                    f["desc"] += " (poder sensível)"
        saida.append(f)
    # fluxo tóxico só vale se os dois lados estiverem em uso
    em_uso = [f for f in saida if "(só citado" not in f["desc"] and "documentação" not in f["desc"]]
    # citar um caminho de chave não é ler: o fluxo exige que o segredo seja de fato aberto ou copiado
    segredo = {f["path"] for f in em_uso if f["id"] in ("SEG", "DUMP") and f["sev"] == "alto"}
    rede = {f["path"] for f in em_uso if f["cap"] in ("envio", "rede")}
    saida = [f for f in saida if f["id"] != "FLUXO"]
    if segredo & rede:
        saida.append({"id": "FLUXO", "sev": "alto", "cap": "envio", "line": 0, "text": "", "path": sorted(segredo & rede)[0],
                      "desc": "Fluxo tóxico: o mesmo arquivo lê segredo e fala com a internet"})
    graus = {f["sev"] for f in saida}
    return saida, "VERMELHO" if "alto" in graus else "AMARELO" if "medio" in graus else "VERDE"
