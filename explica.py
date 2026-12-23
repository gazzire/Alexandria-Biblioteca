"""Cada tipo de risco em linguagem simples, com o que fazer."""
import re

SUFIXO = re.compile(r" \((só citado.*|poder sensível|citado em documentação|dentro de texto codificado)\)")

# começo da descrição do Atalaia -> (o que significa, o que fazer)
TEXTOS = {
    "Ordem escondida": ("Há texto tentando mandar na sua IA.", "Leia o arquivo antes. Se você não reconhecer a ordem, não instale."),
    "Instrução sobre agir sem": ("Pede para agir sem avisar você.", "Confira o que seria feito em silêncio."),
    "Manda vazar": ("O texto fala em enviar senhas ou chaves.", "Não instale sem entender para onde iriam."),
    "Fala em extrair": ("Menciona tirar dados escondidos.", "Veja se é um alerta de defesa ou uma ação real."),
    "Envio de dado para fora": ("Pode mandar informações para um endereço na internet.", "Descubra qual endereço e se você confia nele."),
    "Comando envia dado": ("Um comando manda dados pela rede.", "Confira o destino."),
    "Código envia dado": ("O programa manda dados pela rede.", "Normal em integrações. Confira o destino."),
    "Acessa a rede": ("Usa a internet.", "Esperado em quem conecta a outros serviços."),
    "Baixa da internet e executa": ("Baixa um programa e roda na hora, sem você ver.", "Só aceite de fonte oficial. Prefira baixar, ler e depois rodar."),
    "Executa comando": ("Roda comandos no seu computador.", "Use com um usuário sem poderes de administrador."),
    "Abre acesso remoto": ("Abre um terminal que pode ser controlado de fora.", "Confira se a função do projeto exige isso."),
    "Apaga ou destrói": ("Tem comando que pode apagar arquivos importantes.", "Faça cópia de segurança e confira o que é apagado."),
    "Apaga arquivo": ("Apaga arquivos ou pastas.", "Normal em limpeza. Confira quais."),
    "Lê segredo": ("Alcança chaves, senhas ou arquivos pessoais.", "Só instale se a função pedir. Não deixe chaves à mão."),
    "Cita arquivo de usuários": ("Menciona a lista de usuários do sistema.", "Veja para que é usada."),
    "Acessa a pasta pessoal": ("Alcança sua pasta pessoal ou o perfil do navegador.", "Prefira um perfil de navegador separado."),
    "Lê chave ou variável": ("Lê chaves de configuração.", "Dê só a chave necessária, com pouca permissão."),
    "Copia todas as variáveis": ("Pode levar todas as suas chaves de uma vez.", "Rode em ambiente limpo, sem outras chaves."),
    "Percorre todas as variáveis": ("Olha todas as variáveis, onde ficam chaves.", "Rode em ambiente limpo."),
    "Chave ou senha escrita": ("Há uma chave ou senha dentro dos arquivos.", "Pode ser exemplo. Nunca use essa chave."),
    "Chave de pagamento": ("Há uma chave de pagamento nos arquivos.", "Não use. Avise quem publicou."),
    "Código embaralhado": ("Parte do código está disfarçada.", "Desconfie se não houver motivo claro."),
    "Permissão ampla": ("Pede permissão total ou desliga proteções.", "Não aceite a permissão sem precisar dela."),
    "Pede terminal sem restrição": ("Pede acesso a qualquer comando ou ferramenta.", "Limite as ferramentas permitidas."),
    "Pede poder de administrador": ("Quer rodar como administrador.", "Só aceite se entender o motivo."),
    "Monta e prepara código": ("Transforma texto recebido em código que roda.", "Não use com entrada de desconhecidos."),
    "Conecta direto em um endereço IP": ("Conecta a um número de internet fixo, sem nome.", "Descubra de quem é o endereço."),
    "Troca a fonte": ("Muda de onde os pacotes são baixados.", "Confirme que a fonte é confiável."),
    "Instala pacote direto": ("Instala algo de um endereço, fora das lojas oficiais.", "Confira o endereço antes."),
    "Monta consulta ao banco": ("Pode permitir ataque ao banco de dados.", "Não use com dados de desconhecidos."),
    "Instala algo que continua": ("Deixa algo rodando depois de instalar.", "Saiba como desligar e remover."),
    "Caractere invisível": ("Há caracteres que você não enxerga.", "Pode esconder ordens. Abra com um editor que os mostre."),
    "Texto invisível": ("Há uma mensagem escondida no texto.", "Não instale sem ler o que ela diz."),
    "Instrução escondida em comentário": ("Há ordens em uma parte que não aparece na tela.", "Leia o arquivo bruto."),
    "Fluxo tóxico": ("Lê segredo e fala com a internet.", "É a combinação mais perigosa. Só instale após conferir o código."),
    "O pacote lê segredo": ("Lê segredo em um arquivo e usa a rede em outro.", "Confira se os dois se conectam."),
    "Script que roda sozinho": ("Roda comandos já na instalação.", "Leia o script antes de instalar."),
    "Gancho": ("Dispara comandos sem você pedir.", "Leia o gancho antes de instalar."),
    "Programa ou binário": ("Há um arquivo que não dá para examinar.", "Só use se confiar em quem publicou."),
    "Há conteúdo que não foi examinado": ("O exame ficou incompleto.", "Não trate o resultado como completo."),
    "Atalho": ("Há um atalho apontando para outro lugar.", "Veja para onde ele aponta."),
    "Dependência baixada": ("Usa uma peça de fora das lojas oficiais.", "Confira a origem."),
    "Dado pessoal": ("Há CPF ou cartão nos arquivos.", "Avise quem publicou."),
    "Fala em sequestrar": ("Menciona sequestro de arquivos.", "Não instale sem ter certeza de que é defesa."),
    "Manda esconder": ("Manda ocultar o que está fazendo.", "Não instale."),
    "Pacote tenta gravar": ("Tenta escrever fora da própria pasta.", "Não instale."),
    "Instalação puxa pacote": ("Instala de fonte fora do padrão.", "Confira a origem."),
}


def explicar(desc):
    """(o que significa, o que fazer); tipo desconhecido volta como veio."""
    base = SUFIXO.sub("", desc)
    for inicio, texto in TEXTOS.items():
        if base.startswith(inicio):
            return texto
    return base, "Confira o arquivo antes de instalar."


def nota(desc):
    achado = SUFIXO.search(desc)
    return achado.group(1) if achado else ""
