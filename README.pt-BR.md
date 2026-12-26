<p align="center"><img src="imagens/capa.gif" alt="Alexandria, a grande biblioteca do GitHub" width="960"></p>

[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green)](LICENSE) [![Testes](https://github.com/gazzire/Alexandria-Biblioteca/actions/workflows/testar.yml/badge.svg)](testes/README.md) [![Progresso](https://img.shields.io/badge/dynamic/json?url=https://raw.githubusercontent.com/gazzire/Alexandria-Biblioteca/main/.github/badges/progresso.json&query=$.message&label=Atalaia%20examinou)](.github/badges/progresso.json) · [Aviso legal](AVISO.md)

<a href="README.md"><img src="https://img.shields.io/badge/Read%20in-English-012169?style=for-the-badge" alt="Read in English"></a>

# Alexandria, a Grande Biblioteca do GitHub

**Acesse: https://gazzire.github.io/Alexandria-Biblioteca/**

Repertório de skills, agentes e MCPs da GAZIRE, usado pelo FUSION.

| Parte | Arquivo | O que faz |
|---|---|---|
| Porteiro | `porteiro.py` | Busca, explica o que o item faz e mostra o risco |
| Atalaia | [gazzire/Atalaia](https://github.com/gazzire/Atalaia) | Examina sem executar (commit fixado em `porteiro.py`) |
| Filtro | `contexto.py` | Separa o que o projeto faz do que ele só cita. Prova em `prova.py` |
| Robô | `robo.py` | Duas vezes por dia traz novidades e reexamina o que mudou |
| Revisor | `revisor.py` | Opcional e pago: IA comenta os alertas altos, sem mudar o veredito |
| Conferidor | `conferir.py` | Barra ficha com campo faltando, código repetido ou senha |
| Enxugar | `ferramentas/enxugar/enxugar.mjs` | Lê o que está instalado localmente e aponta o que parece sem uso; cruza com a cor de risco do catálogo |

## Como usar

- No navegador: baixe [alexandria.html](https://gazzire.github.io/Alexandria-Biblioteca/alexandria.html) e abra com dois cliques. Ele é refeito a cada rodada do robô.
- No Claude Code: abra esta pasta e aceite o servidor MCP `porteiro` (`.mcp.json`).
- No terminal: `python3 porteiro.py buscar postgres` e `python3 porteiro.py consultar MCP-0002`.

## Ligar o revisor

Em **Settings → Secrets and variables → Actions** do repositório:

1. Secret `ANTHROPIC_API_KEY` com a chave.
2. Variable `REVISOR` com o valor `sim`.
3. Opcional: variable `REVISOR_MODELO` (padrão `claude-opus-5-6`; o mais barato é `claude-haiku-5-5`).

Para o porteiro usar o revisor no seu computador: `pip install anthropic` e defina `REVISOR=sim` e `ANTHROPIC_API_KEY` no ambiente.

## Destaques

Plugins, skills e MCPs publicados pela Anthropic, pela OpenAI e pelo Google (incluindo Gemini) entram todos, aparecem primeiro e são examinados antes. A estrela indica quem publicou, não ausência de risco.

## Análises externas

Arquivos de outra IA vão em `analises/<CODEX>.json`. Rode `python3 conferir_analises.py --gravar`: só aparece o risco cujo trecho bate com o arquivo no commit informado. Não muda o parecer do Atalaia.

## Comentários

Cada item tem ❤️ gostei, 💬 comentário e ❌ não indico, registrados como Issues do GitHub. Vale o último voto de cada pessoa. Os comentários são de responsabilidade de quem os escreve e não representam a opinião da Alexandria. Não publique ofensas nem acusações sem prova. Para denunciar ou contestar, abra uma Issue. Comentário nunca muda a cor do parecer.

O robô `moderador.py` esconde (não apaga) ofensa, acusação sem prova e spam. Ele usa listas de palavras, então pode errar.

## Cores

| Cor | Significa |
|---|---|
| 🟢 Verde | Nenhum risco encontrado pelas regras |
| 🟡 Amarelo | Confira antes de instalar |
| 🔴 Vermelho | Alerta automático, a confirmar |
| 🔵 Azul | Ainda não examinado |

Nenhuma cor garante que o projeto é isento de risco.

## Sobre o parecer

- Vale só para o commit examinado. Se o projeto mudar, há novo exame e comparação.
- Projeto gigante tem exame parcial (`cobertura.py`), informado no parecer, e nunca sai verde.
- Verde não é garantia. Vermelho significa "confira antes".
- O histórico fica em `pareceres/<CODEX>.json`.

## Fichas

- `fichas/{mcp,skill,agente}/<CODEX>-<nome>.md`, uma por repositório.
- Códigos `MCP-`, `SKL-` e `AGT-`. O `indice.csv` é refeito sozinho.
- Fichas novas do robô ficam com a descrição original e a etiqueta `tradução pendente`.
- Mercado financeiro não entra.

## Créditos

- Direção: gazzire
- Código: Claude Code
- Análises externas (pasta `analises/`): Muse

## De onde vêm as novidades

O robô traz projetos de quatro fontes, duas vezes por dia:

1. Repositórios das empresas destacadas (Anthropic, OpenAI e Google).
2. [Em alta no GitHub](https://github.com/trending), no dia e na semana.
3. Listas *awesome* da comunidade, começando pelos de mais estrelas.
4. Temas do GitHub, por número de estrelas.

Entrar no catálogo não é recomendação: cada item ainda passa pelo exame de risco.

## Tradução

O robô traduz sozinho as fichas novas (`traduzir.py`, modelos do Argos Translate). É tradução de máquina e pode ter erros.
