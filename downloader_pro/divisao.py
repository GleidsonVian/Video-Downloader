"""Divide um vídeo em partes menores sem recodificar (rápido e sem perder qualidade), para caber no WhatsApp."""
import math
import os

from .cortes import rodar_ffmpeg

MARGEM = 0.9  # o ffmpeg corta nos quadros-chave e o tamanho varia: mira 10% abaixo do limite


def partes_necessarias(tamanho, limite):
    """Quantas partes (de tamanho parecido) para cada uma ficar abaixo de 'limite' bytes"""
    return max(1, math.ceil(tamanho / (limite * MARGEM)))


def tempos_de_corte(duracao, partes):
    """Instantes (s) onde o vídeo é cortado para sair em 'partes' partes de mesma duração"""
    return [round(duracao * i / partes, 3) for i in range(1, partes)]


def nomes_das_partes(pasta, partes, prefixo="Parte"):
    """('Parte 1 de 4.mp4', ...) que ainda não existem na pasta; se existirem, usa 'Divisão 2 - Parte 1 de 4.mp4'"""
    extra = 1
    while True:
        nome = prefixo if extra == 1 else f"Divisão {extra} - {prefixo}"
        caminhos = [os.path.join(pasta, f"{nome} {i} de {partes}.mp4") for i in range(1, partes + 1)]
        if not any(os.path.exists(c) for c in caminhos):
            return nome, caminhos
        extra += 1


def dividir(video, duracao, partes, pasta, ao_progresso=None, ao_iniciar=None):
    """Corta 'video' em 'partes' arquivos dentro de 'pasta' e retorna os caminhos criados.

    Sem recodificar (-c copy): o corte cai no quadro-chave mais próximo, então o tamanho das partes varia um pouco.
    """
    os.makedirs(pasta, exist_ok=True)
    nome, caminhos = nomes_das_partes(pasta, partes)
    comando = ["ffmpeg", "-y", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-i", video,
               "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy", "-f", "segment",
               "-segment_times", ",".join(str(t) for t in tempos_de_corte(duracao, partes)),
               "-segment_start_number", "1", "-reset_timestamps", "1",
               "-segment_format_options", "movflags=+faststart",
               os.path.join(pasta, f"{nome} %d de {partes}.mp4")]
    rodar_ffmpeg(comando, duracao, ao_progresso, ao_iniciar)
    return [c for c in caminhos if os.path.exists(c)]
