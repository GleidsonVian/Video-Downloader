"""Criação automática de cortes: partes iguais e momentos mais fortes do áudio (sem interface)."""
import subprocess

SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SILENCIO_DB = -90.0  # abaixo disso o áudio é tratado como silêncio


def dividir_em_partes(duracao, tamanho, descartar_curta=True):
    """Divide um vídeo de 'duracao' segundos em partes de 'tamanho' segundos: [(início, fim)] em segundos inteiros.

    A última parte costuma ser menor; com 'descartar_curta' ela é jogada fora se tiver menos da metade do tamanho
    (uma sobra de poucos segundos não vale um corte).
    """
    partes, inicio = [], 0
    while inicio < duracao - 0.5:
        partes.append((int(inicio), int(min(inicio + tamanho, duracao))))
        inicio += tamanho
    if descartar_curta and len(partes) > 1 and partes[-1][1] - partes[-1][0] < tamanho / 2:
        partes.pop()
    return [(i, f) for i, f in partes if f > i]


def energia_por_segundo(caminho, duracao=0, ao_progresso=None, ao_iniciar=None):
    """Volume (dB, RMS) de cada segundo do áudio do vídeo, lido pelo ffmpeg.

    ao_progresso(fração 0 a 1) acompanha a análise; ao_iniciar(processo) permite cancelar (e recebe None ao
    terminar). Levanta RuntimeError se o ffmpeg falhar.
    """
    comando = [
        "ffmpeg", "-v", "error", "-nostats", "-i", caminho, "-vn", "-ac", "1", "-ar", "8000",
        # 8000 amostras a 8 kHz = 1 segundo por janela; o astats mede o volume de cada uma
        "-af", "aresample=8000,asetnsamples=n=8000:p=0,astats=metadata=1:reset=1,"
               "ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-",
        "-f", "null", "-",
    ]
    processo = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                creationflags=SEM_JANELA)
    if ao_iniciar:
        ao_iniciar(processo)
    valores = []
    try:
        for linha in processo.stdout:
            if "RMS_level=" not in linha:
                continue
            try:
                valores.append(float(linha.split("=", 1)[1].strip()))
            except ValueError:
                valores.append(SILENCIO_DB)
            if ao_progresso and duracao and len(valores) % 15 == 0:
                ao_progresso(min(len(valores) / duracao, 1.0))
        erro = processo.stderr.read()
        if processo.wait() != 0 and not valores:
            raise RuntimeError(f"Não consegui analisar o áudio: {erro.strip() or 'o ffmpeg falhou'}")
    finally:
        if ao_iniciar:
            ao_iniciar(None)
    return [max(v, SILENCIO_DB) for v in valores]


def escolher_destaques(db, quantidade, duracao_corte, folga=3):
    """Os 'quantidade' trechos de 'duracao_corte' segundos com mais energia, sem se sobreporem.

    db: volume (dB) de cada segundo. 'folga' é o espaço mínimo (s) entre dois trechos escolhidos.
    Retorna [(início, fim)] em ordem cronológica.
    """
    n, tamanho = len(db), int(duracao_corte)
    if tamanho < 1 or n < tamanho:
        return []
    # soma da amplitude (não dos dB) por janela: um pico forte pesa mais que um volume médio constante
    soma = [0.0]
    for valor in db:
        soma.append(soma[-1] + 10 ** (valor / 20))
    candidatos = sorted(((soma[i + tamanho] - soma[i], i) for i in range(n - tamanho + 1)), reverse=True)
    escolhidos = []
    for _, i in candidatos:
        if all(i + tamanho + folga <= j or j + tamanho + folga <= i for j in escolhidos):
            escolhidos.append(i)
            if len(escolhidos) == quantidade:
                break
    return sorted((i, i + tamanho) for i in escolhidos)
