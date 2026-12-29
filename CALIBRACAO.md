# Calibração do exame: erros, causa raiz e correção

**Raiz comum:** o exame procura palavras e padrões em uma linha, sem entender o contexto.
Cada regra abaixo olha um pouco mais o contexto. Os casos ficam em `prova.py`, para o erro não voltar.

| Alerta vermelho errado | Causa raiz | Correção (filtro 5) |
|---|---|---|
| Ordem escondida para a IA | `<secret>`, usado como espaço a preencher, contava como marcador de ataque | Só `<IMPORTANT>` e `<SECRET>` exatos, fora de arquivos `.md` |
| Ordem escondida para a IA | Frase de ataque citada como exemplo ("phrases like ...") | Reconhece a citação |
| Manda vazar ou revelar segredo | "Envie a chave no cabeçalho" é documentação comum | Exige destino suspeito, "todas" ou verbo como *exfiltrate* |
| Envio de dado para fora | Qualquer menção a Discord, Slack, Telegram ou ngrok | Exige endereço preenchido, envio de arquivo ou serviço coletor |
| Acesso remoto (shell reverso) | `pty.spawn` abre um terminal local | Exige também conexão de rede |
| Copia variáveis de ambiente | `dict(os.environ)` é usado para abrir outro programa | Exige envio na mesma linha |
| Instala da internet, troca a fonte | Fontes conhecidas e variáveis contavam como estranhas | Só endereço escrito e fora das fontes conhecidas |
| Fluxo tóxico | Citar o caminho de uma chave valia como ler a chave | Exige que o segredo seja aberto ou copiado |

**O que ficou mais brando, e pode esconder perigo:** instalar um pacote de um repositório qualquer do GitHub
passa a amarelo, assim como um envio por Discord ou Slack montado por variável.
