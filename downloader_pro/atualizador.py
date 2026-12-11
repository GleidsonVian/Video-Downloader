"""Atualiza o yt-dlp sem recompilar o programa.

O YouTube muda sempre e o yt-dlp antigo para de baixar. O programa busca a versão nova no GitHub oficial do yt-dlp,
confere o hash (SHA-256) e guarda o arquivo em Atualizações/yt-dlp.zip. Os downloads passam a usar esse arquivo no
lugar do yt-dlp que veio junto com o programa. Para voltar ao original, é só apagar a pasta Atualizações.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
import zipfile

from .config import EXECUTAVEL, PASTA_SCRIPT

PASTA = os.path.join(PASTA_SCRIPT, "Atualizações")
ARQUIVO = os.path.join(PASTA, "yt-dlp.zip")
URL_VERSAO = "https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest"
URL_ARQUIVOS = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"
SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
IGNORAR = "DOWNLOADER_PRO_SEM_ATUALIZACAO"  # liga: usa só o yt-dlp que veio no programa


def comando_base(ignorar_atualizacao=False):
    """Como chamar o yt-dlp: o .exe roda o yt-dlp dele mesmo (veja main.py); pelo Python roda o arquivo atualizado
    (um pacote executável) se houver, senão 'python -m yt_dlp'"""
    if EXECUTAVEL:
        return [sys.executable, "--ytdlp"]
    if os.path.exists(ARQUIVO) and not ignorar_atualizacao:
        return [sys.executable, ARQUIVO]
    return [sys.executable, "-m", "yt_dlp"]


def ambiente(extra=None, ignorar_atualizacao=False):
    """Variáveis de ambiente do processo do yt-dlp (ignorar_atualizacao: usa só o yt-dlp que veio no programa)"""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", **(extra or {})}
    if ignorar_atualizacao:
        env[IGNORAR] = "1"
    return env


def preferir_atualizado():
    """Chamado dentro do processo do yt-dlp (main.py), antes de importar o yt_dlp"""
    if os.path.exists(ARQUIVO) and not os.environ.get(IGNORAR):
        sys.path.insert(0, ARQUIVO)


def chave_da_versao(texto):
    """'2026.12.06' ou '2026.12.06.123456' -> (2026, 12, 6, 123456) para comparar versões"""
    return tuple(int(n) for n in re.findall(r"\d+", texto or ""))


def versao_do_arquivo(caminho=ARQUIVO):
    """Versão do yt-dlp que está dentro do arquivo baixado (lida sem executar nada), ou None"""
    try:
        with zipfile.ZipFile(caminho) as pacote:
            achado = re.search(r"__version__\s*=\s*['\"]([\d.]+)['\"]", pacote.read("yt_dlp/version.py").decode())
        return achado.group(1) if achado else None
    except (OSError, KeyError, zipfile.BadZipFile):
        return None


def versao_em_uso(ignorar_atualizacao=False):
    """Versão que os downloads vão usar agora (roda 'yt-dlp --version'), ou None se não deu para saber"""
    try:
        r = subprocess.run([*comando_base(ignorar_atualizacao), "--version"], capture_output=True, text=True, timeout=60,
                           env=ambiente(ignorar_atualizacao=ignorar_atualizacao), creationflags=SEM_JANELA)
        return r.stdout.strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.SubprocessError):
        return None


def versao_mais_nova():
    """Última versão publicada no GitHub, ou None se não conseguiu consultar (sem internet, por exemplo)"""
    try:
        pedido = urllib.request.Request(URL_VERSAO, headers={"User-Agent": "Downloader-Pro", "Accept": "application/json"})
        with urllib.request.urlopen(pedido, timeout=15) as resposta:
            return json.load(resposta)["tag_name"]
    except (OSError, ValueError, KeyError):
        return None


def verificar():
    """Descobre as versões: retorna (em uso, mais nova no GitHub). Se o arquivo atualizado ficou mais velho que o
    yt-dlp do programa (o .exe foi recompilado com um yt-dlp mais novo), ele é apagado."""
    if os.path.exists(ARQUIVO):
        do_arquivo, do_programa = versao_do_arquivo(), versao_em_uso(ignorar_atualizacao=True)
        if not do_arquivo or (do_programa and chave_da_versao(do_arquivo) <= chave_da_versao(do_programa)):
            try:
                os.remove(ARQUIVO)
            except OSError:
                pass
    return versao_em_uso(), versao_mais_nova()


def _baixar(nome, ao_progresso=None):
    pedido = urllib.request.Request(URL_ARQUIVOS + nome, headers={"User-Agent": "Downloader-Pro"})
    dados, lido = bytearray(), 0
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        total = int(resposta.headers.get("Content-Length") or 0)
        while True:
            pedaco = resposta.read(64 * 1024)
            if not pedaco:
                break
            dados += pedaco
            lido += len(pedaco)
            if ao_progresso and total:
                ao_progresso(lido / total)
    return bytes(dados)


def atualizar(ao_progresso=None):
    """Baixa a versão mais nova do yt-dlp, confere o hash e passa a usá-la. Retorna a versão instalada.

    Levanta RuntimeError com uma mensagem para mostrar ao usuário se algo der errado.
    """
    try:
        programa = _baixar("yt-dlp", ao_progresso)
        somas = _baixar("SHA2-256SUMS").decode("utf-8", "replace")
    except OSError as erro:
        raise RuntimeError(f"Não consegui baixar o yt-dlp novo (sem internet?):\n{erro}") from erro
    esperado = next((l.split()[0] for l in somas.splitlines() if l.split()[-1:] == ["yt-dlp"]), None)
    if not esperado or hashlib.sha256(programa).hexdigest() != esperado.lower():
        raise RuntimeError("O arquivo baixado não bate com o hash oficial do yt-dlp. Por segurança, nada foi "
                           "instalado. Tente de novo mais tarde.")
    os.makedirs(PASTA, exist_ok=True)
    temporario = ARQUIVO + ".novo"
    with open(temporario, "wb") as f:
        f.write(programa)
    versao = versao_do_arquivo(temporario)
    if not versao:
        os.remove(temporario)
        raise RuntimeError("O arquivo baixado não parece ser o yt-dlp.")
    try:
        os.replace(temporario, ARQUIVO)
    except OSError as erro:
        raise RuntimeError("Não consegui trocar o arquivo: tem um download em andamento? Espere terminar e tente "
                           f"de novo.\n{erro}") from erro
    return versao
