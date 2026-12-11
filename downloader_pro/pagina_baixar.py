"""Página "Baixar": baixar vídeo ou música do YouTube."""
import os
import re
import threading
import tkinter as tk

import customtkinter as ctk

from . import atualizador, avisos, cookies, tema, ytdlp
from .arquivos import limpar_temporarios
from .config import PASTA_MUSICAS, PASTA_VIDEOS


class PaginaBaixar:
    def __init__(self, pai, app):
        """app: a janela principal (dá o 'root', os 'processos' em andamento e recebe o que foi baixado)"""
        self.app = app
        self.root = app.root
        self.janela = ctk.CTkFrame(pai, fg_color="transparent")
        self.criar_widgets()

    def criar_widgets(self):
        root = self.janela
        tema.rotulo(root, "Baixar", 26, True).pack(anchor="w", padx=28, pady=(24, 0))
        tema.rotulo(root, "Baixe vídeos e músicas do YouTube e gere cortes prontos para o WhatsApp.", 12,
                    suave=True).pack(anchor="w", padx=28)

        quadro = tema.cartao(root, "Download")
        quadro.pack(fill=tk.X, padx=28, pady=(16, 0))
        self.url_entry = tema.campo(quadro, height=44, placeholder_text="Cole o link do YouTube aqui…")
        self.url_entry.pack(fill=tk.X, padx=16, pady=(10, 0))

        botoes = ctk.CTkFrame(quadro, fg_color="transparent")
        botoes.pack(fill=tk.X, padx=16, pady=(12, 0))
        self.btn_download = tema.botao(botoes, "⬇  Baixar vídeo", tema.VERMELHO, self.start_download_thread, altura=46)
        self.btn_download.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.btn_audio = tema.botao(botoes, "♪  Só áudio (MP3)", tema.ROXO,
                                    lambda: self.start_download_thread(somente_audio=True), altura=46)
        self.btn_audio.pack(side=tk.LEFT, padx=(8, 0))

        self.progress_label = tema.rotulo(quadro, "Aguardando link…", 12, suave=True)
        self.progress_label.pack(anchor="w", padx=16, pady=(14, 0))
        self.progress_bar = tema.barra_progresso(quadro, tema.VERMELHO)
        self.progress_bar.pack(fill=tk.X, padx=16, pady=(6, 0))
        texto, cor = cookies.texto_status()
        self.status_label = tema.rotulo(quadro, texto, 11, suave=True, wraplength=560, justify="left")
        self.status_label.configure(text_color=tema.AMARELO if cor != "gray" else tema.SUAVE)
        self.status_label.pack(anchor="w", padx=16, pady=(6, 6))

        # Versão do yt-dlp: o YouTube muda sempre e o yt-dlp antigo para de baixar
        linha = ctk.CTkFrame(quadro, fg_color="transparent")
        linha.pack(fill=tk.X, padx=16, pady=(0, 14))
        self.versao_label = tema.rotulo(linha, "yt-dlp: verificando a versão…", 11, suave=True)
        self.versao_label.pack(side=tk.LEFT)
        self.btn_versao = tema.botao(linha, "Verificar", tema.CINZA, self.verificar_versao, altura=28, width=150,
                                     state="disabled")
        self.btn_versao.pack(side=tk.RIGHT)
        self.nova_versao = None  # versão nova disponível (texto), se houver

        # Aparece quando um vídeo termina de baixar: leva direto para o editor
        self.btn_editar = tema.botao(root, "✂  Cortar este vídeo  →", tema.AZUL, self.app.editar_ultimo_baixado,
                                     altura=50)
        self.root.after(800, self.verificar_versao)  # depois da janela abrir, sem atrasar a abertura

    def na_tela(self, funcao, *args, **kwargs):
        self.app.na_tela(funcao, *args, **kwargs)

    # --- Versão do yt-dlp ---
    def verificar_versao(self):
        """Consulta (em segundo plano) a versão do yt-dlp em uso e a mais nova do GitHub; ou, se já há versão nova
        avisada, baixa e instala"""
        if self.nova_versao:
            self.atualizar_ytdlp()
            return
        self.btn_versao.configure(state="disabled", text="Verificando…")
        threading.Thread(target=self.rodar_verificacao, daemon=True).start()

    def rodar_verificacao(self):
        atual, nova = atualizador.verificar()
        self.na_tela(self.mostrar_versao, atual, nova)

    def mostrar_versao(self, atual, nova):
        if not atual:
            texto, cor, botao = "yt-dlp: não consegui ler a versão", tema.AMARELO, "Verificar de novo"
        elif nova and atualizador.chave_da_versao(nova) > atualizador.chave_da_versao(atual):
            self.nova_versao = nova
            texto, cor, botao = f"yt-dlp {atual} — versão nova: {nova}", tema.AMARELO, "Atualizar"
        elif nova:
            texto, cor, botao = f"yt-dlp {atual} · atualizado ✓", tema.VERDE_TEXTO, "Verificar de novo"
        else:
            texto, cor, botao = f"yt-dlp {atual} · sem internet para verificar", tema.SUAVE, "Verificar de novo"
        self.versao_label.configure(text=texto, text_color=cor)
        self.btn_versao.configure(state="normal", text=botao, fg_color=(tema.VERDE if self.nova_versao else tema.CINZA)[0],
                                  hover_color=(tema.VERDE if self.nova_versao else tema.CINZA)[1])

    def atualizar_ytdlp(self):
        if self.app.processos.get("download") and self.app.processos["download"].poll() is None:
            avisos.avisar(self.root, "Espere o download terminar para atualizar o yt-dlp.", "aviso")
            return
        self.btn_versao.configure(state="disabled", text="Baixando…")
        threading.Thread(target=self.rodar_atualizacao, daemon=True).start()

    def rodar_atualizacao(self):
        try:
            versao = atualizador.atualizar(
                ao_progresso=lambda f: self.na_tela(self.versao_label.configure, text=f"Baixando o yt-dlp novo… {f * 100:.0f}%"))
            self.nova_versao = None
            self.na_tela(avisos.avisar, self.root, f"yt-dlp atualizado para {versao}", "sucesso")
            self.na_tela(self.mostrar_versao, versao, versao)
        except RuntimeError as erro:
            self.na_tela(avisos.avisar, self.root, str(erro).split("\n")[0], "erro", detalhes=str(erro))
            self.na_tela(self.mostrar_versao, atualizador.versao_em_uso(), self.nova_versao)

    def musica_baixada(self, caminho):
        self.progress_label.configure(text="Música pronta! Adicione-a em \"Áudio do corte\" no editor.")
        self.app.musica_baixada(caminho)

    # --- Download ---
    def start_download_thread(self, somente_audio=False):
        threading.Thread(target=self.download, args=(somente_audio,), daemon=True).start()

    def mostrar_progresso(self, percent, somente_audio):
        if percent >= 100:
            texto = "Convertendo para MP3…" if somente_audio else "Mesclando áudio e vídeo (quase pronto)…"
        else:
            texto = f"Baixando: {percent}%"
        self.na_tela(self.progress_bar.set, percent / 100)
        self.na_tela(self.progress_label.configure, text=texto)

    def download(self, somente_audio=False):
        url = self.url_entry.get().strip()
        if not url:
            self.na_tela(avisos.avisar, self.root, "Cole o link do vídeo primeiro.", "aviso")
            return

        self.na_tela(self.btn_download.configure, state="disabled")
        self.na_tela(self.btn_audio.configure, state="disabled")
        os.makedirs(PASTA_MUSICAS if somente_audio else PASTA_VIDEOS, exist_ok=True)
        arquivo_cookies = cookies.achar_cookies()
        baixar = lambda paralelos: ytdlp.baixar(
            url, paralelos, arquivo_cookies, somente_audio,
            ao_progresso=lambda p: self.mostrar_progresso(p, somente_audio),
            ao_iniciar=lambda p: self.app.processos.__setitem__("download", p))

        try:
            # Se o vídeo já foi baixado antes, o yt-dlp reaproveita o arquivo
            caminho, erro, alertas = baixar(8)
            if erro and "not a bot" not in erro and "live event" not in erro:
                # Pedaços quebrados no YouTube travam o download em paralelo; um por vez, o
                # yt-dlp pula esses pedaços. Continua de onde parou, sem baixar tudo de novo.
                self.na_tela(self.progress_label.configure, text="Tentando de novo em modo seguro (mais lento)…")
                caminho, erro, alertas = baixar(1)
            if erro:
                raise RuntimeError(erro)
            limpar_temporarios(caminho)
            self.na_tela(self.status_label.configure, text="Concluído com sucesso!", text_color=tema.VERDE_TEXTO)
            if any("no longer valid" in alerta for alerta in alertas):
                self.na_tela(self.status_label.configure, text_color=tema.AMARELO,
                             text="Baixou, mas seus cookies não valem mais — exporte de novo antes que o YouTube bloqueie")
                self.na_tela(avisos.avisar, self.root, "Seus cookies do YouTube não valem mais: exporte de novo "
                             "antes que o YouTube bloqueie.", "aviso", segundos=10)
            titulo = os.path.splitext(os.path.basename(caminho))[0]
            if somente_audio:
                self.na_tela(self.musica_baixada, caminho)
                self.na_tela(avisos.avisar, self.root, f"Música baixada: {titulo}", "sucesso")
            else:
                self.na_tela(self.app.video_baixado, caminho)
                self.na_tela(self.progress_label.configure, text="Pronto! Vídeo carregado no editor.")
                self.na_tela(self.btn_editar.pack, fill=tk.X, padx=28, pady=(16, 0))
                self.na_tela(avisos.avisar, self.root, f"Vídeo baixado: {titulo}", "sucesso", segundos=6)
                self.na_tela(self.app.atualizar_biblioteca)
        except Exception as e:
            erro = re.sub(r'\x1b\[[0-9;]*m', '', str(e))
            dica = ytdlp.dica_do_erro(erro, bool(arquivo_cookies))
            # O aviso mostra só a primeira linha da dica; o texto completo (erro + dica + passos) fica em "Detalhes"
            self.na_tela(avisos.avisar, self.root, dica.split("\n")[0], "erro",
                         detalhes=f"Ocorreu um problema: {erro}\n\n{dica}")
            self.na_tela(self.status_label.configure, text="Erro no processo", text_color=tema.VERMELHO_TEXTO)
        finally:
            self.na_tela(self.btn_download.configure, state="normal")
            self.na_tela(self.btn_audio.configure, state="normal")
            self.na_tela(self.progress_bar.set, 0)
