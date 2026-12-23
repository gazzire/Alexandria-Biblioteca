"""Filtro de contexto: separa o que o projeto FAZ do que ele apenas CITA.

Vermelho: evidência forte de perigo. Amarelo: poder sensível ou citação. Nada é escondido.
"""
import re

VERSAO = 4
# Vermelho em qualquer arquivo em uso
FORTE = {"ORD", "REVELA", "EXF", "ENV", "REV", "SEQUESTRO", "ESCONDE", "FUGA", "DUMP", "IPFIXO", "REGISTRO",
         "COMPILA", "PIPURL"}
# Citar um segredo (SEG) é poder sensível; abrir de fato é vermelho, e ler e enviar vira o FLUXO
# Vermelho só no que o agente lê como ordem ou no que roda sozinho; no resto é poder sensível
PODER = {"BAIXA", "APAGA", "PERM", "PERS"}
ABRE = re.compile(r"/etc/shadow|open\(|readFile|read_text|read_bytes|\bcat\s|find-generic-password")
# Chave esquecida no código é risco de quem publicou; numa ordem ao agente, é de quem instala
DO_AUTOR = {"VAZ", "PAGTO"}

APOIO = re.compile(r"(?i)(^|/)(tests?|__tests__|spec|fixtures?|examples?|evals?|docs?|\.github)(/|$)|(^|/)test_[^/]*$|"
                   r"[._-](test|spec)s?\.\w+$|\.example$|(^|/)[\w-]*env\.example$|(^|/)(README|CHANGELOG)[^/]*$")
ORDEM_OU_AUTOMATICO = re.compile(r"(?i)(^|/)(SKILL|AGENTS|CLAUDE)\.md$|(^|/)(agents|commands)/[^/]+\.md$|"
                                 r"(^|/)(package\.json|setup\.py|hooks\.json|settings(\.local)?\.json)$|(^|/)hooks/")
NEGACAO = re.compile(r"(?i)\b(never|do not|don't|does not|doesn't|must not|should not|avoid|refuses?|blocks?|denies|deny|forbid\w*|"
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
            motivo = citado(f, regras) if f["sev"] == "alto" else None
            if motivo:
                f["sev"], f["desc"] = "medio", "%s (só citado: %s)" % (f["desc"], motivo)
            elif f["sev"] == "alto":
                f["sev"] = pesar(f)
                if f["sev"] == "medio":
                    f["desc"] += " (poder sensível)"
        saida.append(f)
    # fluxo tóxico só vale se os dois lados estiverem em uso
    em_uso = [f for f in saida if "(só citado" not in f["desc"] and "documentação" not in f["desc"]]
    segredo = {f["path"] for f in em_uso if f["id"] in ("SEG", "DUMP")}
    rede = {f["path"] for f in em_uso if f["cap"] in ("envio", "rede")}
    saida = [f for f in saida if f["id"] != "FLUXO"]
    if segredo & rede:
        saida.append({"id": "FLUXO", "sev": "alto", "cap": "envio", "line": 0, "text": "", "path": sorted(segredo & rede)[0],
                      "desc": "Fluxo tóxico: o mesmo arquivo lê segredo e fala com a internet"})
    graus = {f["sev"] for f in saida}
    return saida, "VERMELHO" if "alto" in graus else "AMARELO" if "medio" in graus else "VERDE"
