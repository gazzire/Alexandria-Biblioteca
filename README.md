<p align="center"><img src="imagens/capa.gif" alt="Alexandria, the great library of GitHub" width="960"></p>

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE) [![Tests](https://github.com/gazzire/Alexandria-Biblioteca/actions/workflows/testar.yml/badge.svg)](testes/README.md) [![Progress](https://img.shields.io/badge/dynamic/json?url=https://raw.githubusercontent.com/gazzire/Alexandria-Biblioteca/main/.github/badges/progresso.json&query=$.message&label=Atalaia%20examinou)](.github/badges/progresso.json) · [Legal notice](AVISO.en.md)

<a href="README.pt-BR.md"><img src="https://img.shields.io/badge/Ler%20em-Portugu%C3%AAs-009c3b?style=for-the-badge" alt="Ler em Português"></a>

# Alexandria, the Great Library of GitHub

**Visit: https://gazzire.github.io/Alexandria-Biblioteca/** (site in Portuguese)

GAZIRE's collection of skills, agents and MCP servers, used by FUSION.

| Part | File | What it does |
|---|---|---|
| Doorman | `porteiro.py` | Searches, explains what each item does and shows the risk |
| Atalaia | [gazzire/Atalaia](https://github.com/gazzire/Atalaia) | Examines without executing (commit pinned in `porteiro.py`) |
| Filter | `contexto.py` | Separates what a project does from what it only mentions. Proof in `prova.py` |
| Robot | `robo.py` | Twice a day brings in new items and re-examines what changed |
| Reviewer | `revisor.py` | Optional and paid: AI comments on high alerts, without changing the verdict |
| Checker | `conferir.py` | Blocks records with a missing field, a repeated code or a password |
| Enxugar | `ferramentas/enxugar/enxugar.mjs` | Reads what is installed locally and flags what seems unused; cross-references risk color with the catalog |

## How to use it

- In the browser: download [alexandria.html](https://gazzire.github.io/Alexandria-Biblioteca/alexandria.html) and double-click it. It is regenerated after every robot run.
- In Claude Code: open this folder and accept the `porteiro` MCP server (`.mcp.json`).
- In the terminal: `python3 porteiro.py buscar postgres` and `python3 porteiro.py consultar MCP-0002`.

## Turning on the reviewer

In the repository's **Settings → Secrets and variables → Actions**:

1. Secret `ANTHROPIC_API_KEY` with the key.
2. Variable `REVISOR` with the value `sim`.
3. Optional: variable `REVISOR_MODELO` (default `claude-opus-5-6`; the cheapest is `claude-haiku-5-5`).

For the doorman to use the reviewer on your computer: `pip install anthropic` and set `REVISOR=sim` and `ANTHROPIC_API_KEY` in the environment.

## Highlights

Plugins, skills and MCP servers published by Anthropic, OpenAI and Google (including Gemini) are all included, appear first and are examined first. The star shows who published it, not the absence of risk.

## External analyses

Files from another AI go in `analises/<CODEX>.json`. Run `python3 conferir_analises.py --gravar`: only risks whose excerpt matches the file at the given commit are shown. It does not change Atalaia's verdict.

## Comments

Each item has ❤️ liked, 💬 comment and ❌ do not recommend, recorded as GitHub Issues. Each person's latest vote counts. Comments are the responsibility of their authors and do not represent Alexandria's opinion. Do not post insults or unproven accusations. To report or dispute, open an Issue. A comment never changes the verdict color.

The robot `moderador.py` hides (does not delete) insults, unproven accusations and spam. It uses word lists, so it can get things wrong.

## Colors

| Color | Meaning |
|---|---|
| 🟢 Green | No risk found by the rules |
| 🟡 Yellow | Check before installing |
| 🔴 Red | Automatic alert, to be confirmed |
| 🔵 Blue | Not examined yet |

No color guarantees that a project is free of risk.

## About the verdict

- It applies only to the examined commit. If the project changes, there is a new examination and comparison.
- A giant project gets a partial examination (`cobertura.py`), stated in the verdict, and is never green.
- Green is not a guarantee. Red means "check first".
- The history is kept in `pareceres/<CODEX>.json`.

## Records

- `fichas/{mcp,skill,agente}/<CODEX>-<name>.md`, one per repository.
- Codes `MCP-`, `SKL-` and `AGT-`. `indice.csv` rebuilds itself.
- New records from the robot keep the original description and the tag `tradução pendente` (translation pending).
- Financial markets are not included.

## Credits

- Direction: gazzire
- Code: Claude Code
- External analyses (`analises/` folder): Muse

## Where new items come from

The robot brings in projects from four sources, twice a day:

1. Repositories of the highlighted companies (Anthropic, OpenAI and Google).
2. [GitHub Trending](https://github.com/trending), daily and weekly.
3. Community *awesome* lists, starting with the most starred.
4. GitHub topics, by number of stars.

Being in the catalog is not a recommendation: every item still goes through the risk examination.

## Translation

The robot translates new records on its own (`traduzir.py`, Argos Translate models). It is machine translation and may contain errors.

## O Sábio

Três leitores (`leitores.py`) varrem o projeto sem IA: **instalação**, **dados** e **ordens à IA**. O Sábio
(`sabio.py`) recebe os trechos e responde **não instale**, **use com cuidado**, **sem sinal de perigo** ou
**não sei**, com o motivo e o arquivo. Se parte do projeto ficou de fora, ele não pode dizer "sem sinal de perigo".
É uma segunda opinião sobre os vermelhos: **não muda a cor**.

**Desligado por enquanto:** a IA gratuita usada (GitHub Models) foi desativada.
