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


# mesma ordem de TEXTOS
INGLES = [
    ("There is text trying to give orders to your AI.", "Read the file first. If you don't recognise the order, don't install."),
    ("Asks to act without telling you.", "Check what would be done silently."),
    ("The text talks about sending passwords or keys.", "Don't install without knowing where they would go."),
    ("Mentions extracting hidden data.", "See whether it is a defence warning or a real action."),
    ("May send information to an internet address.", "Find out which address and whether you trust it."),
    ("A command sends data over the network.", "Check the destination."),
    ("The program sends data over the network.", "Normal in integrations. Check the destination."),
    ("Uses the internet.", "Expected in tools that connect to other services."),
    ("Downloads a program and runs it right away, unseen.", "Only accept it from an official source. Better: download, read, then run."),
    ("Runs commands on your computer.", "Use a user without administrator rights."),
    ("Opens a terminal that can be controlled remotely.", "Check whether the project really needs it."),
    ("Has a command that can delete important files.", "Back up first and check what gets deleted."),
    ("Deletes files or folders.", "Normal in cleanup. Check which ones."),
    ("Can reach keys, passwords or personal files.", "Install only if the feature needs it. Keep keys out of reach."),
    ("Mentions the system user list.", "See what it is used for."),
    ("Reaches your home folder or browser profile.", "Prefer a separate browser profile."),
    ("Reads configuration keys.", "Give only the key it needs, with few permissions."),
    ("Can take all your keys at once.", "Run it in a clean environment with no other keys."),
    ("Looks through all environment variables, where keys live.", "Run it in a clean environment."),
    ("There is a key or password inside the files.", "It may be an example. Never use that key."),
    ("There is a payment key in the files.", "Don't use it. Tell the publisher."),
    ("Part of the code is disguised.", "Be wary if there is no clear reason."),
    ("Asks for full permission or turns protections off.", "Don't grant it unless you need to."),
    ("Asks for access to any command or tool.", "Limit the allowed tools."),
    ("Wants to run as administrator.", "Accept only if you understand why."),
    ("Turns received text into code that runs.", "Don't use it with input from strangers."),
    ("Connects to a fixed IP address with no name.", "Find out who owns the address."),
    ("Changes where packages are downloaded from.", "Make sure the source is trustworthy."),
    ("Installs something from an address outside official stores.", "Check the address first."),
    ("May allow an attack on the database.", "Don't use it with data from strangers."),
    ("Leaves something running after installation.", "Learn how to stop and remove it."),
    ("Contains characters you cannot see.", "They may hide orders. Open with an editor that shows them."),
    ("There is a hidden message in the text.", "Don't install without reading it."),
    ("There are orders in a part that is not shown on screen.", "Read the raw file."),
    ("Reads secrets and talks to the internet.", "The most dangerous combination. Install only after checking the code."),
    ("Reads secrets in one file and uses the network in another.", "Check whether the two connect."),
    ("Runs commands during installation.", "Read the script before installing."),
    ("Triggers commands without you asking.", "Read the hook before installing."),
    ("There is a file that cannot be examined.", "Use only if you trust the publisher."),
    ("The exam was incomplete.", "Don't treat the result as complete."),
    ("There is a shortcut pointing elsewhere.", "See where it points."),
    ("Uses a part from outside official stores.", "Check where it comes from."),
    ("There are ID or card numbers in the files.", "Tell the publisher."),
    ("Mentions file hijacking (ransomware).", "Don't install unless you are sure it is a defence."),
    ("Orders to hide what it is doing.", "Don't install."),
    ("Tries to write outside its own folder.", "Don't install."),
    ("Installs from a non-standard source.", "Check where it comes from."),
]
assert len(INGLES) == len(TEXTOS)
NOTAS = {"poder sensível": "sensitive capability", "citado em documentação": "mentioned in documentation",
         "dentro de texto codificado": "inside encoded text"}


def explicar(desc, ingles=False):
    """(o que significa, o que fazer); tipo desconhecido volta como veio."""
    base = SUFIXO.sub("", desc)
    for n, (inicio, texto) in enumerate(TEXTOS.items()):
        if base.startswith(inicio):
            return INGLES[n] if ingles else texto
    return base, "Check the file before installing." if ingles else "Confira o arquivo antes de instalar."


def nota(desc):
    achado = SUFIXO.search(desc)
    return achado.group(1) if achado else ""


def nota_ingles(desc):
    texto = nota(desc)
    return "only mentioned, not executed" if texto.startswith("só citado") else NOTAS.get(texto, texto)
