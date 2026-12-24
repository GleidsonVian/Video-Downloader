"""Gerador de títulos para vídeos de roda de capoeira (sem interface).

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


def _preencher(modelo, emojis, nome, parceiro, data):
    texto = modelo.format(e=random.choice(emojis), nome=nome, parceiro=parceiro, data=data)
    return " ".join(texto.split())


def gerar(quantidade, data, nome="", parceiro=""):
    """Títulos diferentes entre si. Sem 'nome', são vídeos de outras pessoas jogando.

    Com 'nome' o vídeo é do próprio usuário (e 'parceiro' é com quem ele joga, se houver). Em vídeos de
    outras pessoas, 'parceiro' pode trazer os nomes de quem joga. Retorna uma lista de textos.
    """
    data, nome, parceiro = data.strip(), nome.strip(), parceiro.strip()
    if nome:
        modelos, emojis = (EU_COM_PARCEIRO if parceiro else EU_SOZINHO), EMOJIS_EU
    elif parceiro:
        modelos, emojis, nome = OUTROS_COM_NOMES, EMOJIS_OUTROS, parceiro
    else:
        modelos, emojis = OUTROS_SEM_NOMES, EMOJIS_OUTROS
    modelos = random.sample(modelos, len(modelos))  # embaralha: cada modelo só se repete depois de todos usados
    titulos = []
    for i in range(quantidade):
        for _ in range(20):  # com mais títulos que modelos, o emoji diferente evita cópias idênticas
            titulo = _preencher(modelos[i % len(modelos)], emojis, nome, parceiro, data)
            if titulo not in titulos:
                break
        titulos.append(titulo)
    return titulos
