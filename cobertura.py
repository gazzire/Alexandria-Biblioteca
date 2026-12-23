"""Projeto gigante: examina primeiro o que roda e o que a IA obedece, até um limite, e diz o que ficou de fora."""
import io
import re
import stat
import zipfile
from pathlib import PurePosixPath

LIMITE = 20_000_000  # bytes de texto por exame; abaixo disso o projeto é lido por inteiro

PRIMEIRO = re.compile(r"(?i)(^|/)(SKILL|AGENTS|CLAUDE)\.md$|(^|/)(package\.json|setup\.py|pyproject\.toml|hooks\.json|"
                      r"\.?mcp\.json|server\.json|plugin\.json|settings(\.local)?\.json|Dockerfile|Makefile)$|"
                      r"\.(sh|ps1|bat)$|(^|/)(hooks|agents|commands)/[^/]+\.(md|js|ts|py)$")
# por que um arquivo ficou de fora; vale a primeira regra que casar
MOTIVOS = [(nome, re.compile(r)) for nome, r in (
    ("código de terceiros", r"(?i)(^|/)(node_modules|vendor|third_party)/"),
    ("testes", r"(?i)(^|/)(tests?|__tests__|fixtures?|snapshots?)/|[._-](test|spec)\.\w+$|\.snap$"),
    ("documentação", r"(?i)(^|/)docs?/"),
    ("traduções", r"(?i)(^|/)(locales?|i18n|translations?)/|\.po$"),
    ("imagens, vídeos e fontes", r"(?i)\.(png|jpe?g|gif|webp|ico|svg|mp[34]|woff2?|ttf|pdf)$"),
    ("dados e arquivos gerados", r"(?i)\.(jsonl|csv|lock|map)$|-lock\.\w+$"),
)]
CODIGO = re.compile(r"(?i)\.(py|js|ts|mjs|cjs|tsx|jsx|rs|go|rb|java|php|c|cpp|swift|kt)$")


def prioridade(nome):
    if PRIMEIRO.search(nome):
        return 0
    if CODIGO.search(nome):
        return 1
    return 2


def motivo(nome):
    for rotulo, regra in MOTIVOS:
        if regra.search(nome):
            return rotulo
    return None


def anotar(fora, rotulo, nome):
    item = fora.setdefault(rotulo, [0, []])
    item[0] += 1
    if len(item[1]) < 3:
        item[1].append(nome)


def examinar(motor, url):
    """Devolve (achados, cobertura, fora). Os dois últimos são None quando tudo foi lido."""
    dados = motor.fetch_github(url)
    z = zipfile.ZipFile(io.BytesIO(dados))
    arquivos = [i for i in z.infolist() if not i.is_dir()]
    scan = motor.Scan()
    peso = sum(i.file_size for i in arquivos if not i.filename.lower().endswith(motor.ASSETS))
    if peso <= LIMITE:
        scan.archive("repo.zip", dados, 0)
        return scan.finish()[0], None, None
    lidos, gasto, fora = 0, 0, {}
    # fontes curtas primeiro: cobrem mais arquivos dentro do mesmo limite
    for i in sorted(arquivos, key=lambda i: (prioridade(i.filename), i.file_size)):
        nome = "repo.zip!" + i.filename
        if i.filename.startswith("/") or ".." in PurePosixPath(i.filename).parts:
            scan.add("FUGA", "alto", "oculto", "Pacote tenta gravar arquivo fora da própria pasta", nome)
        if stat.S_ISLNK(i.external_attr >> 16):
            scan.add("LINK", "medio", "oculto", "Atalho (symlink) dentro do pacote", nome)
        else:
            curto = i.filename.split("/", 1)[-1]
            porque = motivo(curto) or ("passou do limite de leitura" if gasto + i.file_size > LIMITE else None)
            if porque:
                anotar(fora, porque, curto)
            else:
                gasto += i.file_size
                lidos += 1
                scan.file(nome, z.read(i), 1)
    return scan.finish()[0], [lidos, len(arquivos)], fora
