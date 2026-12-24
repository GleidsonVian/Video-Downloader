"""Formato vertical (9:16) para YouTube Shorts, Reels e Status: filtros do ffmpeg (sem interface)."""

LARGURA, ALTURA = 1080, 1920
LIMITE_SHORTS = 180  # segundos: o YouTube só põe nos Shorts vídeos verticais (ou quadrados) de até 3 minutos

# Nome mostrado na tela -> modo
FORMATOS = {
    "Original (horizontal)": None,
    "Vertical 9:16 · fundo desfocado": "desfoque",
    "Vertical 9:16 · cortar o centro": "corte",
}


def grafo(modo, entrada="", saida="", u=0):
    """Pedaço de filtro que deixa o vídeo em 1080x1920.

    'desfoque': o vídeo inteiro fica no meio e o fundo é ele mesmo ampliado e borrado (não perde nada da imagem).
    'corte': preenche a tela inteira e corta as laterais (perde o que fica fora do centro).
    'entrada' e 'saida' são rótulos opcionais ("[v0]"), para usar dentro de um filter_complex; 'u' deixa os rótulos
    internos únicos quando o grafo aparece várias vezes no mesmo filtro.
    """
    if modo == "corte":
        return (f"{entrada}scale={LARGURA}:{ALTURA}:force_original_aspect_ratio=increase,"
                f"crop={LARGURA}:{ALTURA}{saida}")
    # O fundo é borrado em tamanho pequeno e depois ampliado: fica liso e custa bem menos processamento
    return (f"{entrada}split[d{u}a][d{u}b];"
            f"[d{u}a]scale={LARGURA // 4}:{ALTURA // 4}:force_original_aspect_ratio=increase,"
            f"crop={LARGURA // 4}:{ALTURA // 4},boxblur=8:2,scale={LARGURA}:{ALTURA}[d{u}f];"
            f"[d{u}b]scale={LARGURA}:{ALTURA}:force_original_aspect_ratio=decrease:force_divisible_by=2[d{u}v];"
            f"[d{u}f][d{u}v]overlay=(W-w)/2:(H-h)/2{saida}")
