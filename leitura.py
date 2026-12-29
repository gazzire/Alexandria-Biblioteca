"""Grava, nos alertas vermelhos, o que os três leitores acharam: arquivo e linha, sem copiar código.

Não usa IA e não muda a cor: aponta onde a pessoa deve olhar antes de instalar.
"""
import json
import time

import contexto
import leitores
import porteiro
from conferir import campo

MINUTOS = 30  # o resto fica para a próxima execução


def resumo(pacote, regras, alertados):
    achados, lidos, total, sobrou = leitores.ler(pacote, regras, alertados)
    return {"lidos": lidos, "total": total, "sobrou": sobrou,
            "achados": {nome: [[caminho, linha] for caminho, linha, _ in lista] for nome, lista in achados.items()}}


def pendentes():
    fichas = sorted(porteiro.fichas(), key=lambda t: (not porteiro.destaque(campo(t, "Link")),
                                                     -int(campo(t, "Estrelas") or 0), campo(t, "Link")))
    for ficha in fichas:
        historico = porteiro.historico(campo(ficha, "CODEX"))
        if historico and historico[-1]["veredito"] == "VERMELHO" \
                and historico[-1].get("filtro") == contexto.VERSAO and "leitura" not in historico[-1]:
            yield ficha, historico


def principal():
    motor = porteiro.motor()
    regras = {r[0]: r[4] for r in motor.RULES}
    fim = time.monotonic() + MINUTOS * 60
    baixado, pacote, lido, feitos = None, None, {}, 0  # várias fichas vêm do mesmo repositório: lê uma vez só
    for ficha, historico in pendentes():
        if time.monotonic() > fim:
            break
        codigo, atual = campo(ficha, "CODEX"), historico[-1]
        endereco = "%s/tree/%s" % (campo(ficha, "Link").split("/tree/")[0].rstrip("/"), atual["commit"])
        try:
            alertados = frozenset(r[2] for r in atual["riscos"] if r[0] == "alto")
            if (endereco, alertados) not in lido:
                if endereco != baixado:
                    baixado, pacote = None, motor.fetch_github(endereco)
                    baixado = endereco
                lido[endereco, alertados] = resumo(pacote, regras, alertados)
            atual["leitura"] = lido[endereco, alertados]
        except Exception as e:  # download ou zip com problema: tenta de novo na próxima
            print("%s: não li (%s)" % (codigo, type(e).__name__))
            continue
        (porteiro.RAIZ / "pareceres" / (codigo + ".json")).write_text(
            json.dumps(historico, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        feitos += 1
    print("%d alertas lidos pelos três leitores" % feitos)


if __name__ == "__main__":
    principal()
