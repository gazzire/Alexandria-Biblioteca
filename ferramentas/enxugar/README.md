# Enxugar

Lê o que está instalado no Claude Code (MCPs, plugins, skills) e mostra o que está **usado**
e o que está **PARADO**, segundo o histórico local. Quando um item parado se parece com algo
do catálogo da Alexandria, mostra o código para conferir o risco antes de decidir.

    node ferramentas/enxugar/enxugar.mjs [--dias 30] [pasta-do-projeto]

Não chama IA, não usa rede e não altera nada. Roda fora deste repositório também (o
cruzamento com o catálogo só funciona rodando daqui de dentro).

Limites: só Claude Code; conta apenas o histórico do computador onde roda; não mede acerto;
o cruzamento com o catálogo é por texto parecido, não é garantia do mesmo projeto — confirme
sempre com `python3 porteiro.py consultar <codigo>` antes de confiar na cor de risco.

Origem: https://github.com/gazzire/Help--IA
