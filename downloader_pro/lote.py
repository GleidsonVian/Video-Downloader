"""Geração de vários cortes de uma vez: vários ao mesmo tempo e retomando de onde parou (sem interface)."""
import hashlib
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor

from .trilha import como_lista

ARQUIVO = ".progresso.json"  # fica na pasta dos cortes: nome do corte -> assinatura de como ele foi gerado


def _arquivo(caminho):
    """Identifica um arquivo pelo caminho, tamanho e data (se ele mudar, o corte precisa ser refeito)"""
    try:
        info = os.stat(caminho)
        return [caminho, info.st_size, int(info.st_mtime)]
    except OSError:
        return [caminho]


def assinatura(video, inicio, fim, opcoes, vinhetas=None):
    """Resumo de TUDO que muda o resultado de um corte (trecho, áudio, logo...). A placa de vídeo não conta: ela
    muda a velocidade, não o corte."""
    ajustes = {k: v for k, v in opcoes.items() if k not in ("usar_gpu", "musica")}
    dados = {"video": _arquivo(video), "trecho": [inicio, fim], "opcoes": ajustes,
             "musicas": [_arquivo(m) for m in como_lista(opcoes.get("musica"))]}
    if vinhetas:
        dados["vinhetas"] = {"abertura": _arquivo(vinhetas["abertura"]) if vinhetas["abertura"] else None,
                             "encerramento": _arquivo(vinhetas["encerramento"]) if vinhetas["encerramento"] else None,
                             "duracao_imagem": vinhetas["duracao_imagem"]}
    return hashlib.sha1(json.dumps(dados, sort_keys=True, default=str).encode()).hexdigest()


class Manifesto:
    """Registro dos cortes concluídos numa pasta. Um corte só entra aqui DEPOIS de terminar, então um arquivo que
    existe mas não consta (o computador desligou no meio) é refeito."""

    def __init__(self, pasta):
        self.caminho = os.path.join(pasta, ARQUIVO)
        self.trava = threading.Lock()
        try:
            with open(self.caminho, encoding="utf-8") as f:
                self.dados = json.load(f)
        except (OSError, ValueError):
            self.dados = {}

    def _salvar(self):
        try:
            with open(self.caminho, "w", encoding="utf-8") as f:
                json.dump(self.dados, f)
        except OSError:
            pass  # sem o registro o programa só perde a retomada, o corte em si não é afetado

    def pronto(self, arquivo, assinatura_atual):
        """O corte já foi gerado exatamente com estas opções e o arquivo continua lá?"""
        with self.trava:
            return os.path.exists(arquivo) and self.dados.get(os.path.basename(arquivo)) == assinatura_atual

    def iniciar(self, arquivo):
        """Vai (re)gerar este corte: o registro antigo deixa de valer"""
        with self.trava:
            if self.dados.pop(os.path.basename(arquivo), None) is not None:
                self._salvar()

    def concluir(self, arquivo, assinatura_atual):
        with self.trava:
            self.dados[os.path.basename(arquivo)] = assinatura_atual
            self._salvar()


def executar(tarefas, trabalhar, paralelos, ao_andamento, cancelar=None):
    """Roda 'trabalhar(i, tarefa, ao_fracao)' para cada tarefa, 'paralelos' ao mesmo tempo.

    trabalhar retorna True se gerou o corte e False se pulou (já estava pronto); ao_fracao(0 a 1) informa o
    andamento daquela tarefa. ao_andamento(prontos, total, fracao_geral, em_andamento) é chamado a cada mudança
    (de várias threads). No primeiro erro nenhuma tarefa nova começa; as que já estão rodando terminam.
    'cancelar' (threading.Event): quando ligado, nada novo começa e as falhas das que estavam rodando não contam
    como erro (o ffmpeg foi encerrado de propósito). Retorna (gerados, pulados, [(índice, erro)]).
    """
    cancelar = cancelar or threading.Event()
    total = len(tarefas)
    trava = threading.Lock()
    parciais, contagem, erros = {}, {"gerados": 0, "pulados": 0}, []
    parou = threading.Event()

    def avisar():
        with trava:
            prontos = contagem["gerados"] + contagem["pulados"]
            geral = (prontos + sum(parciais.values())) / total
            rodando = len(parciais)
        ao_andamento(prontos, total, geral, rodando)

    def rodar(i):
        if parou.is_set() or cancelar.is_set():
            return
        with trava:
            parciais[i] = 0.0

        def fracao(f):
            parciais[i] = f
            avisar()
        try:
            gerou = trabalhar(i, tarefas[i], fracao)
            with trava:
                contagem["gerados" if gerou else "pulados"] += 1
        except Exception as erro:
            if not cancelar.is_set():
                with trava:
                    erros.append((i, erro))
                parou.set()
        finally:
            with trava:
                parciais.pop(i, None)
        avisar()

    with ThreadPoolExecutor(max_workers=max(1, paralelos)) as grupo:
        list(grupo.map(rodar, range(total)))
    return contagem["gerados"], contagem["pulados"], erros
