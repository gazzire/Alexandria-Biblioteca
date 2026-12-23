"""Traduz para português as fichas marcadas com "tradução pendente". Gratuito, sem chave.

Usa os modelos do Argos Translate (https://github.com/argosopentech/argos-translate), baixados na hora.
Requer: pip install ctranslate2 sentencepiece
"""
import io
import json
import re
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from conferir import SEGREDO

RAIZ = Path(__file__).resolve().parent
MODELOS = {par: "https://argos-net.com/v1/translate-%s-1_9.argosmodel" % par for par in ("en_pb", "zh_en")}
CHINES = re.compile(r"[\u4e00-\u9fff]")
OUTRAS = re.compile(r"[\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff\u0600-\u06ff]")  # sem modelo: ficam como estão
PENDENTE = "tradução pendente"
prontos = {}


def modelo(par):
    if par not in prontos:
        import ctranslate2
        import sentencepiece
        pasta = Path(tempfile.mkdtemp())
        req = urllib.request.Request(MODELOS[par], headers={"User-Agent": "alexandria"})
        with urllib.request.urlopen(req, timeout=300) as r:
            zipfile.ZipFile(io.BytesIO(r.read(400_000_000))).extractall(pasta)
        raiz = next(pasta.rglob("metadata.json")).parent
        meta = json.loads((raiz / "metadata.json").read_text(encoding="utf-8"))
        prontos[par] = (ctranslate2.Translator(str(raiz / "model"), device="cpu"),
                        sentencepiece.SentencePieceProcessor(model_file=str(raiz / "sentencepiece.model")),
                        meta.get("target_prefix") or "")
    return prontos[par]


def passar(par, texto):
    motor, sp, prefixo = modelo(par)
    frases = [f for f in re.split(r"(?<=[.!?。！？])\s*", texto) if f.strip()]
    lotes = [sp.encode(f, out_type=str) for f in frases]
    saida = motor.translate_batch(lotes, beam_size=4, replace_unknowns=True, max_decoding_length=256,
                                  target_prefix=[[prefixo]] * len(lotes) if prefixo else None)
    partes = ["".join(s.hypotheses[0]).replace("▁", " ").replace(prefixo, "").strip() if prefixo
              else sp.decode(s.hypotheses[0]).strip() for s in saida]
    return " ".join(" ".join(partes).replace("▁", " ").split())  # sobra do separador de palavras do modelo


def traduzir_ficha(texto, traduz=passar):
    """Devolve a ficha traduzida, ou None quando não dá para traduzir."""
    antes, resto = texto.split("## O que faz\n\n", 1)
    original = resto.split("\n", 1)[0]
    if OUTRAS.search(original):
        return None
    ingles = traduz("zh_en", original) if CHINES.search(original) else original
    portugues = " ".join(traduz("en_pb", ingles).split())
    if not portugues or SEGREDO.search(portugues) or len(portugues) > 3 * len(ingles) + 80:
        return None  # saída vazia ou disparatada: melhor manter o original
    novo = "%s## O que faz\n\n%s\n\n## Descrição original\n\n%s\n" % (antes, portugues, " ".join(ingles.split()))
    if ingles != original:
        novo += "\n## Texto de origem\n\n%s\n" % original
    return novo.replace(PENDENTE, "tradução automática", 1)


if __name__ == "__main__":
    feitas = falhas = 0
    for arquivo in sorted(RAIZ.glob("fichas/*/*.md")):
        texto = arquivo.read_text(encoding="utf-8")
        if PENDENTE not in texto:
            continue
        novo = traduzir_ficha(texto)
        if novo:
            arquivo.write_text(novo, encoding="utf-8")
            feitas += 1
            if feitas <= 8:
                print(arquivo.stem, "->", novo.split("## O que faz\n\n")[1].split("\n")[0])
        else:
            falhas += 1
    print("%d traduzidas, %d mantidas no original" % (feitas, falhas))
