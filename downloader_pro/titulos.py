"""Gerador de títulos para vídeos de roda de capoeira ou de samba (sem interface).

Modelos usam {nome} (quem joga), {parceiro} (com quem joga) e {data}. Os vídeos do próprio usuário usam emojis
de jogo/energia; os de outras pessoas, emojis de roda/música, para os dois tipos não parecerem iguais.
"""
import random

LIMITE_YOUTUBE = 100  # caracteres que o YouTube aceita no título

# --- Eu jogando (com parceiro) ---
EU_COM_PARCEIRO = [
    "{e} {nome} x {parceiro} | Jogo de Capoeira na Roda | {data}",
    "{e} {nome} jogando com {parceiro} | Roda de Capoeira {data}",
    "{e} Jogo bonito: {nome} e {parceiro} na roda | {data}",
    "{e} {nome} vs {parceiro} | Capoeira ao vivo | {data}",
    "{e} Quando {nome} encontra {parceiro} na roda 🥁 | {data}",
    "{e} {nome} e {parceiro} | Jogo de dentro da roda | {data}",
    "{e} Roda de Capoeira: {nome} x {parceiro} ({data})",
    "{e} {parceiro} entra pra jogar com {nome} | Capoeira {data}",
    "{e} Jogo de Capoeira | {nome} e {parceiro} | {data}",
    "{e} {nome} no jogo com {parceiro} 🎶 Capoeira {data}",
    "{e} Capoeira: {nome} x {parceiro} | Roda {data}",
    "{e} Jogaço! {nome} e {parceiro} na roda | {data}",
]
# --- Eu jogando (sem parceiro) ---
EU_SOZINHO = [
    "{e} {nome} jogando na Roda de Capoeira | {data}",
    "{e} Jogo de Capoeira | {nome} na roda | {data}",
    "{e} {nome} ao vivo na roda 🥁 | Capoeira {data}",
    "{e} Roda de Capoeira: jogo do {nome} ({data})",
    "{e} {nome} entra na roda e joga! | Capoeira {data}",
    "{e} Capoeira | {nome} no jogo | {data}",
]
EMOJIS_EU = ["🔥", "🥋", "💪", "⚡", "🤸", "🥁"]

# --- Outras pessoas jogando ---
OUTROS_COM_NOMES = [
    "{e} {nome} na Roda de Capoeira | {data}",
    "{e} Jogo de Capoeira: {nome} | {data}",
    "{e} {nome} jogando na roda | Capoeira {data}",
    "{e} Olha o jogo de {nome}! Roda de Capoeira {data}",
    "{e} Roda de Capoeira | Jogo de {nome} ({data})",
    "{e} {nome} no jogo | Capoeira ao vivo {data}",
    "{e} Capoeira na roda: {nome} | {data}",
    "{e} O jogo de {nome} na roda 🎶 | {data}",
]
OUTROS_SEM_NOMES = [
    "{e} Roda de Capoeira | Jogo na roda | {data}",
    "{e} Jogo de Capoeira ao vivo | {data}",
    "{e} Roda de Capoeira: jogo bonito de ver | {data}",
    "{e} Capoeira na roda | Jogo ao som do berimbau | {data}",
    "{e} Roda de Capoeira ({data}) | Jogo na roda",
    "{e} Jogo de dentro da roda | Capoeira {data}",
    "{e} Olha esse jogo! Roda de Capoeira | {data}",
    "{e} Capoeira ao vivo | Roda {data}",
    "{e} Jogo de Capoeira na roda 🥁 | {data}",
    "{e} Roda de Capoeira | {data} | Berimbau, palmas e jogo",
]
EMOJIS_OUTROS = ["🎶", "👏", "🪘", "🥁", "🎵", "🤝", "🌟"]

# --- Roda de samba ---
SAMBA_EU_COM_PARCEIRO = [
    "{e} {nome} e {parceiro} | Roda de Samba | {data}",
    "{e} {nome} x {parceiro} no samba | Roda de Samba {data}",
    "{e} Roda de Samba: {nome} com {parceiro} ({data})",
    "{e} {nome} e {parceiro} botando pra tocar | Samba {data}",
    "{e} Samba de primeira com {nome} e {parceiro} | {data}",
    "{e} {nome} chamou {parceiro} pro samba 🎶 | Roda {data}",
    "{e} Roda de Samba ao vivo | {nome} e {parceiro} | {data}",
    "{e} Quando {nome} e {parceiro} se encontram no samba | {data}",
    "{e} {nome} e {parceiro} na roda | Samba raiz {data}",
    "{e} Pagode na roda: {nome} e {parceiro} | {data}",
]
SAMBA_EU_SOZINHO = [
    "{e} {nome} na Roda de Samba | {data}",
    "{e} Roda de Samba ao vivo | {nome} | {data}",
    "{e} {nome} botando pra tocar | Samba {data}",
    "{e} Samba de primeira com {nome} | {data}",
    "{e} {nome} no samba | Roda de Samba ({data})",
    "{e} Samba raiz: {nome} na roda | {data}",
]
EMOJIS_SAMBA_EU = ["🔥", "🎤", "🎸", "🪘", "🥁", "💃"]
SAMBA_OUTROS_COM_NOMES = [
    "{e} {nome} na Roda de Samba | {data}",
    "{e} Roda de Samba ao vivo com {nome} | {data}",
    "{e} Samba de primeira: {nome} | {data}",
    "{e} {nome} no samba | Roda {data}",
    "{e} O samba de {nome} na roda 🎶 | {data}",
    "{e} Samba raiz com {nome} | {data}",
    "{e} Pagode na roda: {nome} | {data}",
    "{e} Roda de Samba ({data}) | {nome}",
]
SAMBA_OUTROS_SEM_NOMES = [
    "{e} Roda de Samba ao vivo | {data}",
    "{e} Samba de primeira na roda | {data}",
    "{e} Roda de Samba | Samba raiz | {data}",
    "{e} Pagode na roda 🎶 | {data}",
    "{e} Roda de Samba: ninguém ficou parado! | {data}",
    "{e} Samba ao vivo na roda | {data}",
    "{e} Olha esse samba! Roda de Samba | {data}",
    "{e} Roda de Samba ({data}) | Cavaco, pandeiro e voz",
    "{e} Clima de samba na roda | {data}",
    "{e} Samba na roda | Tarde de música e alegria | {data}",
]
EMOJIS_SAMBA_OUTROS = ["🎶", "👏", "🪘", "🥁", "🎵", "💃", "🌟"]

CAPOEIRA, SAMBA = "Capoeira", "Samba"
ESTILOS = {
    CAPOEIRA: (EU_COM_PARCEIRO, EU_SOZINHO, EMOJIS_EU, OUTROS_COM_NOMES, OUTROS_SEM_NOMES, EMOJIS_OUTROS),
    SAMBA: (SAMBA_EU_COM_PARCEIRO, SAMBA_EU_SOZINHO, EMOJIS_SAMBA_EU, SAMBA_OUTROS_COM_NOMES,
            SAMBA_OUTROS_SEM_NOMES, EMOJIS_SAMBA_OUTROS),
}


def _preencher(modelo, emoji, nome, parceiro, data):
    texto = modelo.format(e=emoji, nome=nome, parceiro=parceiro, data=data)
    return " ".join(texto.split())


def _escolher_modelos(estilo, nome, parceiro):
    """(modelos, emojis, nome a usar) conforme o tipo de vídeo"""
    eu_com, eu_so, emojis_eu, outros_com, outros_sem, emojis_outros = ESTILOS[estilo]
    if nome:
        return (eu_com if parceiro else eu_so), emojis_eu, nome
    if parceiro:
        return outros_com, emojis_outros, parceiro
    return outros_sem, emojis_outros, nome


def _todos_diferentes(modelos, emojis, nome, parceiro, data):
    """Todos os títulos possíveis, sem repetir, espalhando os modelos (nenhum modelo aparece duas vezes seguidas
    antes de todos os outros terem aparecido) e com os emojis embaralhados."""
    modelos = random.sample(modelos, len(modelos))
    por_modelo = [random.sample(emojis, len(emojis)) for _ in modelos]
    textos = [_preencher(m, por_modelo[i][r], nome, parceiro, data)
              for r in range(len(emojis)) for i, m in enumerate(modelos)]
    return list(dict.fromkeys(textos))


def capacidade(data, nome="", parceiro="", estilo=CAPOEIRA):
    """Quantos títulos diferentes existem para esse tipo de vídeo (acima disso, alguns se repetem)"""
    modelos, emojis, nome = _escolher_modelos(estilo, nome.strip(), parceiro.strip())
    return len(_todos_diferentes(modelos, emojis, nome, parceiro.strip(), data.strip()))


def gerar(quantidade, data, nome="", parceiro="", estilo=CAPOEIRA, inicio=1, numerar=False):
    """Títulos diferentes entre si, até o limite de 'capacidade()'. Sem 'nome', são vídeos de outras pessoas jogando.

    Com 'nome' o vídeo é do próprio usuário (e 'parceiro' é com quem ele joga, se houver). Em vídeos de
    outras pessoas, 'parceiro' pode trazer os nomes de quem joga. Retorna uma lista de textos.
    'numerar' põe " | Parte N" no fim (N começa em 'inicio'); por padrão não numera.
    """
    data, nome, parceiro = data.strip(), nome.strip(), parceiro.strip()
    modelos, emojis, nome = _escolher_modelos(estilo, nome, parceiro)
    titulos = []
    while len(titulos) < quantidade:  # passou da capacidade: recomeça com outra ordem (aí alguns se repetem)
        titulos += _todos_diferentes(modelos, emojis, nome, parceiro, data)
    titulos = titulos[:quantidade]
    if numerar:
        titulos = [f"{t} | Parte {inicio + i}" for i, t in enumerate(titulos)]
    return titulos
