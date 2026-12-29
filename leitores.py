"""Os três leitores do Sábio. São programas, sem IA: varrem o projeto e separam o que ele precisa ver.

Leitor 1: instalação. Leitor 2: dados e poder. Leitor 3: ordens à IA. Nada baixado é executado.
"""
import io
import re
import zipfile

import contexto

LEITORES = {
    "instalação": ("BAIXA", "PIPURL", "REGISTRO", "PERS", "COMPILA"),
    "dados": ("SEG", "DUMP", "ENV", "EXF", "IPFIXO", "REV", "SEQUESTRO", "FUGA", "APAGA", "PERM"),
    "ordens": ("ORD", "REVELA", "ESCONDE", "EXF"),
}
POR_LEITOR = 3
MAIOR = 500_000  # bytes; arquivo maior que isso conta como não lido
INSTALA = re.compile(r"""^\s*"(pre|post)?install"\s*:""")


def arquivos(pacote):
    """(caminho, texto ou None) de cada arquivo do zip. None = não dá para ler."""
    with zipfile.ZipFile(io.BytesIO(pacote)) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            caminho = info.filename.split("/", 1)[-1]
            if info.file_size > MAIOR:
                yield caminho, None
                continue
            dados = z.read(info)
            yield caminho, None if b"\0" in dados[:4000] else dados.decode("utf-8", "replace")


def ler(pacote, regras, alertados=()):
    """Devolve os trechos de cada leitor, quantos arquivos foram lidos e se sobrou algo sem mostrar."""
    achados = {nome: [] for nome in LEITORES}
    lidos = total = 0
    for caminho, texto in arquivos(pacote):
        total += 1
        if texto is None:
            continue
        lidos += 1
        linhas = texto.splitlines()
        apoio = contexto.APOIO.search(caminho) and not contexto.ORDEM_OU_AUTOMATICO.search(caminho)
        for nome, ids in LEITORES.items():
            for n, linha in enumerate(linhas):
                if len(linha) > 2000:
                    linha = linha[:2000]
                achou = next((m for m in (regras[i].search(linha) for i in ids if i in regras) if m), None)
                if not achou and nome == "instalação" and caminho.endswith("package.json"):
                    achou = INSTALA.search(linha)
                if not achou:
                    continue
                volta = linhas[max(0, n - 1):n] + [linha[max(0, achou.start() - 150):achou.end() + 150]] + linhas[n + 1:n + 2]
                # primeiro o que o exame marcou, depois o código em uso, por último teste e documentação
                peso = 0 if caminho in alertados else 2 if apoio else 1
                achados[nome].append((peso, caminho, n + 1, "\n".join(x[:300] for x in volta)))
                break  # um trecho por arquivo para cada leitor
    sobrou = any(len(v) > POR_LEITOR for v in achados.values())
    return {nome: [t[1:] for t in sorted(v)[:POR_LEITOR]] for nome, v in achados.items()}, lidos, total, sobrou
