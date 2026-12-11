"""Projeto do editor salvo em disco: cortes, músicas, logo e opções, para continuar de onde parou (sem interface)."""
import json
import os

from .config import PASTA_SCRIPT

ARQUIVO = os.path.join(PASTA_SCRIPT, "Projeto salvo.json")
VERSAO = 1


def salvar(estado, arquivo=None):
    """Grava o projeto. Escreve num arquivo temporário e troca no fim: uma queda de energia no meio da gravação
    não estraga o projeto que já estava salvo. Retorna False se não conseguiu gravar."""
    arquivo = arquivo or ARQUIVO
    temporario = arquivo + ".tmp"
    try:
        with open(temporario, "w", encoding="utf-8") as f:
            json.dump({"versao": VERSAO, **estado}, f, ensure_ascii=False, indent=1)
        os.replace(temporario, arquivo)
        return True
    except OSError:
        return False


def carregar(arquivo=None):
    """O projeto salvo (dict) ou None se não há, ou se o arquivo está ilegível"""
    try:
        with open(arquivo or ARQUIVO, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return None
    return dados if isinstance(dados, dict) and dados.get("versao") == VERSAO else None
