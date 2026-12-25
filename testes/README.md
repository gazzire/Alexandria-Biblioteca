# Testes do motor

Cobre as partes puras, sem rede: `conferir.py`, `contexto.py`, `cobertura.py`. Não testa
`porteiro.py`, `robo.py` nem `revisor.py` de ponta a ponta, porque dependem do GitHub, do
Atalaia (clonado à parte) ou de uma chave de IA — ver `preencher_licencas` em `robo.py` como
exemplo de como testar essa parte isolando a chamada de rede.

    python3 -m unittest discover -t . -s testes -v

Roda sozinho a cada push e pull request (`.github/workflows/testar.yml`).
