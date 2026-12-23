"""Robô moderador: esconde comentário com ofensa, acusação sem prova ou spam. Não usa IA e não apaga.

Roda no GitHub Actions a cada comentário novo ou editado. O dono e os colaboradores não são moderados.
"""
import json
import os
import re
import unicodedata
import urllib.request

# textos já sem acento e em minúsculas
OFENSA = re.compile(r"\b(idiota|imbecil|otari[oa]|babaca|vagabund[oa]|canalha|safad[oa]|arrombad[oa]|cuzao|corno|desgracad[oa]|"
                    r"fdp|filh[oa] da puta|put[ao]|merda|porra|caralho|idiots?|morons?|assholes?|fuck\w*|shit\w*|bastards?|bitch\w*|dumbass)\b")
ACUSACAO = re.compile(r"\b(golpe|golpista|virus|malware|roub\w+|ladr\w+|fraude|criminos[oa]|scam\w*|fraud\w*|steals?|thief|backdoor)\b")
NEGACAO = re.compile(r"\b(nao|not|no|sem|without|nem)\b[^.!?\n]{0,25}$")
PROVA = re.compile(r"https?://|\b[\w./-]+\.(py|js|ts|tsx|sh|json|ya?ml|md|go|rs|rb|java|ps1|toml|txt)\b")

MOTIVOS = {
    "ofensa": "contém ofensa ou palavrão / contains insults or swearing",
    "acusacao": "faz acusação sem prova: informe um link ou arquivo e linha / accuses without evidence: add a link or file and line",
    "spam": "parece spam / looks like spam",
}


def limpo(texto):
    sem = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sem if not unicodedata.combining(c))


def julgar(texto):
    """Devolve 'ofensa', 'acusacao', 'spam' ou None."""
    t = limpo(texto or "")
    if OFENSA.search(t):
        return "ofensa"
    linhas = [l.strip() for l in t.split("\n") if len(l.strip()) > 10]
    if len(re.findall(r"https?://", t)) > 5 or any(linhas.count(l) > 4 for l in set(linhas)):
        return "spam"
    if not PROVA.search(t) and any(not NEGACAO.search(t[:a.start()]) for a in ACUSACAO.finditer(t)):
        return "acusacao"
    return None


def api(metodo, caminho, corpo):
    req = urllib.request.Request(
        "https://api.github.com" + caminho, data=json.dumps(corpo).encode(), method=metodo,
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "moderador-alexandria",
                 "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        resposta = json.loads(r.read() or b"{}")
    if resposta.get("errors"):
        raise RuntimeError("GitHub recusou: " + json.dumps(resposta["errors"])[:300])
    return resposta


def moderar(evento, repo):
    issue, comentario = evento["issue"], evento.get("comment")
    alvo = comentario or issue
    if alvo.get("author_association") in ("OWNER", "MEMBER", "COLLABORATOR") or alvo["user"]["type"] == "Bot":
        return None
    motivo = julgar(alvo.get("body") if comentario else "%s\n%s" % (issue["title"], issue.get("body") or ""))
    if not motivo:
        return None
    base = "/repos/%s/issues/%d" % (repo, issue["number"])
    aviso = ("Ocultado pela moderação automática: %s.\n\nO robô pode errar. Para contestar, responda aqui ou edite "
             "e aguarde a revisão do responsável. / Hidden by automatic moderation. The robot can be wrong."
             % MOTIVOS[motivo])
    if comentario:
        api("POST", "/graphql", {
            "query": "mutation($id:ID!,$c:ReportedContentClassifiers!){minimizeComment(input:{subjectId:$id,classifier:$c}){clientMutationId}}",
            "variables": {"id": comentario["node_id"], "c": "SPAM" if motivo == "spam" else "ABUSE"}})
        api("POST", base + "/comments", {"body": aviso})
    else:
        codigo = re.search(r"\[([A-Z]{3}-\d{4})\]", issue["title"])
        api("PATCH", base, {"title": ("%s " % codigo.group(0) if codigo else "") + "Relato ocultado pela moderação",
                            "body": aviso, "state": "closed"})
    return motivo


if __name__ == "__main__":
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        print(moderar(json.load(f), os.environ["GITHUB_REPOSITORY"]) or "liberado")
