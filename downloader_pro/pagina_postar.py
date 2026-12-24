"""Página "Postar": envia os vídeos de uma pasta para o YouTube Studio, cada um com seu título e agendado."""
import os
import re
import threading
import tkinter as tk
from datetime import date, datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import agenda, avisos, lixeira, robo_youtube, tema
from .config import EXT_VIDEO, PASTA_CORTES, PASTA_SCRIPT
from .sistema import agendar as agendar_na_tela

REGISTRO = os.path.join(PASTA_SCRIPT, "Postagens feitas.txt")  # o que já foi postado (os arquivos vão para a Lixeira)


def ordem_natural(nome):
    """'Parte 2' antes de 'Parte 10'"""
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", nome)]


class PaginaPostar:
    def __init__(self, pai, app):
        self.app = app
        self.raiz = pai.winfo_toplevel()
        self.janela = ctk.CTkFrame(pai, fg_color="transparent")
        self.pasta = ""
        self.videos = []
        self.cancelado = threading.Event()
        self.thread = None
        self.criar_widgets()

    def criar_widgets(self):
        j = self.janela
        j.columnconfigure(0, weight=3, uniform="p")
        j.columnconfigure(1, weight=2, uniform="p")
        j.rowconfigure(0, weight=1)

        # --- Esquerda: pasta, títulos e prévia ---
        esquerda = tema.cartao(j, "Vídeos e títulos")
        esquerda.grid(row=0, column=0, sticky="nsew", padx=(16, 8), pady=(16, 8))
        linha = ctk.CTkFrame(esquerda, fg_color="transparent")
        linha.pack(fill=tk.X, padx=16, pady=(10, 0))
        tema.botao(linha, "Escolher pasta…", tema.AZUL, self.escolher_pasta, altura=34).pack(side=tk.LEFT)
        self.rotulo_pasta = tema.rotulo(esquerda, "Nenhuma pasta escolhida", 11, suave=True, wraplength=560,
                                        justify="left")
        self.rotulo_pasta.pack(anchor="w", padx=16, pady=(6, 0))
        tema.rotulo(esquerda, "Títulos (um por linha, na ordem dos vídeos). Gere na aba Títulos e clique em "
                    "\"Usar na postagem\".", 11, suave=True, wraplength=560, justify="left").pack(
            anchor="w", padx=16, pady=(10, 2))
        self.caixa_titulos = ctk.CTkTextbox(esquerda, height=150, fg_color=tema.CAMPO, text_color=tema.TEXTO,
                                            font=tema.fonte(12), corner_radius=8)
        self.caixa_titulos.pack(fill=tk.X, padx=16)
        self.caixa_titulos.bind("<KeyRelease>", lambda e: self.atualizar_previa())
        tema.rotulo(esquerda, "Como vai ficar", 12, True, suave=True).pack(anchor="w", padx=16, pady=(12, 2))
        self.previa = ctk.CTkTextbox(esquerda, fg_color=tema.CAMPO, text_color=tema.TEXTO, font=tema.fonte(12),
                                     corner_radius=8, state="disabled", wrap="none")
        self.previa.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 14))

        # --- Direita: agendamento e opções ---
        direita = ctk.CTkScrollableFrame(j, fg_color="transparent")
        direita.grid(row=0, column=1, sticky="nsew", padx=(8, 16), pady=(16, 8))
        quadro = tema.cartao(direita, "Agendamento")
        quadro.pack(fill=tk.X)
        self.agendar = tk.BooleanVar(value=True)
        tema.chave(quadro, "Agendar as publicações (desligado: publica na hora)", self.agendar,
                   self.atualizar_previa).pack(anchor="w", padx=16, pady=(10, 0))
        self.por_dia = self.novo_campo(quadro, "Vídeos por dia", lambda pai: tema.menu(
            pai, [str(n) for n in range(1, 11)], comando=lambda _: self.mudou_por_dia(), largura=80))
        self.por_dia.set("3")
        self.campo_data = self.novo_campo(quadro, "A partir do dia", lambda pai: tema.campo(pai, width=110))
        self.campo_data.insert(0, date.today().strftime("%d/%m/%Y"))
        self.campo_horas = self.novo_campo(quadro, "Horários", lambda pai: tema.campo(pai, width=210))
        for campo in (self.campo_data, self.campo_horas):
            campo.bind("<KeyRelease>", lambda e: self.atualizar_previa())
        self.mudou_por_dia(atualizar=False)
        tema.rotulo(quadro, "Cada dia usa estes horários. Os que já passaram hoje são pulados.", 11, suave=True,
                    wraplength=300, justify="left").pack(anchor="w", padx=16, pady=(4, 12))

        outras = tema.cartao(direita, "Opções")
        outras.pack(fill=tk.X, pady=(12, 0))
        self.excluir = tk.BooleanVar(value=True)
        tema.chave(outras, "Mandar o vídeo para a Lixeira depois de postar", self.excluir).pack(
            anchor="w", padx=16, pady=(10, 0))
        tema.rotulo(outras, "Descrição (opcional, igual para todos)", 12, suave=True).pack(anchor="w", padx=16,
                                                                                            pady=(10, 2))
        self.descricao = ctk.CTkTextbox(outras, height=70, fg_color=tema.CAMPO, text_color=tema.TEXTO,
                                        font=tema.fonte(12), corner_radius=8)
        self.descricao.pack(fill=tk.X, padx=16, pady=(0, 12))
        tema.rotulo(direita, "Na primeira vez abre um Chrome só do programa: entre na sua conta do Google nele. "
                    "O login fica salvo.", 11, suave=True, wraplength=330, justify="left").pack(
            anchor="w", padx=6, pady=(10, 0))

        # --- Embaixo ---
        embaixo = ctk.CTkFrame(j, fg_color="transparent")
        embaixo.grid(row=1, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 14))
        embaixo.columnconfigure(0, weight=1)
        self.btn = tema.botao(embaixo, "POSTAR NO YOUTUBE", tema.AZUL, self.iniciar, altura=50)
        self.btn.grid(row=0, column=0, sticky="ew")
        self.label = tema.rotulo(embaixo, "", 12, suave=True)
        self.label.grid(row=1, column=0, pady=(8, 0))
        self.barra = tema.barra_progresso(embaixo)
        self.barra.grid(row=2, column=0, sticky="ew", pady=(6, 0))
        self.atualizar_previa()

    def novo_campo(self, quadro, texto, criar):
        """Rótulo à esquerda e o campo (criado por criar(pai)) à direita; devolve o campo"""
        linha = ctk.CTkFrame(quadro, fg_color="transparent")
        linha.pack(fill=tk.X, padx=16, pady=(8, 0))
        tema.rotulo(linha, texto, 12, suave=True).pack(side=tk.LEFT)
        widget = criar(linha)
        widget.pack(side=tk.RIGHT)
        return widget

    def na_tela(self, funcao, *args, **kwargs):
        agendar_na_tela(self.janela, funcao, *args, **kwargs)

    # --- Dados da página ---
    def mudou_por_dia(self, atualizar=True):
        self.campo_horas.delete(0, "end")
        self.campo_horas.insert(0, ", ".join(agenda.horarios_do_dia(int(self.por_dia.get()))))
        if atualizar:
            self.atualizar_previa()

    def escolher_pasta(self):
        pasta = filedialog.askdirectory(parent=self.raiz, title="Pasta com os vídeos para postar",
                                        initialdir=PASTA_CORTES if os.path.isdir(PASTA_CORTES) else PASTA_SCRIPT)
        if pasta:
            self.definir_pasta(os.path.normpath(pasta))

    def definir_pasta(self, pasta):
        self.pasta = pasta
        self.rotulo_pasta.configure(text=pasta, text_color=tema.TEXTO)
        self.ler_videos()
        self.atualizar_previa()

    def ler_videos(self):
        try:
            nomes = sorted((n for n in os.listdir(self.pasta) if n.lower().endswith(EXT_VIDEO)), key=ordem_natural)
        except OSError:
            nomes = []
        self.videos = [os.path.join(self.pasta, n) for n in nomes]

    def receber_titulos(self, lista):
        """Chamado pela página Títulos"""
        self.caixa_titulos.delete("1.0", "end")
        self.caixa_titulos.insert("1.0", "\n".join(lista))
        self.atualizar_previa()

    def titulos(self):
        return [t.strip() for t in self.caixa_titulos.get("1.0", "end").splitlines() if t.strip()]

    def horarios_e_datas(self):
        """Datas de publicação de cada vídeo, ou None (publicar na hora). Levanta ValueError se algo estiver errado"""
        if not self.agendar.get():
            return None
        horarios = agenda.ler_horarios(self.campo_horas.get())
        if not horarios:
            raise ValueError("Digite pelo menos um horário, ex.: 09:00, 13:00, 19:00")
        return agenda.planejar(len(self.videos), agenda.ler_data(self.campo_data.get()), horarios)

    def atualizar_previa(self):
        linhas, titulos = [], self.titulos()
        try:
            datas = self.horarios_e_datas() if self.videos else None
            erro = ""
        except ValueError as e:
            datas, erro = None, str(e)
        if not self.videos:
            linhas.append("Escolha uma pasta com vídeos.")
        elif erro:
            linhas.append(erro)
        else:
            for i, video in enumerate(self.videos):
                quando = datas[i].strftime("%d/%m %H:%M") if datas else "na hora"
                titulo = titulos[i] if i < len(titulos) else "⚠ SEM TÍTULO"
                linhas.append(f"{i + 1:>2}. {os.path.basename(video)}  →  {quando}  →  {titulo}")
            if len(titulos) < len(self.videos):
                linhas.append(f"\n⚠ Faltam {len(self.videos) - len(titulos)} título(s): são {len(self.videos)} vídeos.")
        self.previa.configure(state="normal")
        self.previa.delete("1.0", "end")
        self.previa.insert("1.0", "\n".join(linhas))
        self.previa.configure(state="disabled")

    # --- Postar ---
    def modo_cancelar(self):
        self.cancelado.clear()
        self.btn.configure(text="✕  CANCELAR", fg_color=tema.VERMELHO[0], hover_color=tema.VERMELHO[1],
                           command=self.cancelar, state="normal")

    def modo_postar(self):
        self.btn.configure(text="POSTAR NO YOUTUBE", fg_color=tema.AZUL[0], hover_color=tema.AZUL[1],
                           command=self.iniciar, state="normal")

    def cancelar(self):
        """Para depois do passo atual; o vídeo que estava subindo não é apagado do PC"""
        self.cancelado.set()
        self.btn.configure(text="Cancelando…", state="disabled")

    def postando(self):
        return bool(self.thread and self.thread.is_alive())

    def encerrar(self):
        if self.postando():
            if not messagebox.askyesno("Postagem em andamento", "O robô ainda está postando. Fechar e cancelar?",
                                       parent=self.raiz):
                return False
            self.cancelado.set()
        return True

    def iniciar(self):
        if not robo_youtube.disponivel():
            avisos.avisar(self.raiz, "Falta instalar o Playwright. No terminal: python -m pip install playwright",
                          "erro", segundos=10)
            return
        self.ler_videos()
        if not self.videos:
            avisos.avisar(self.raiz, "Escolha uma pasta que tenha vídeos.", "aviso")
            return
        titulos = self.titulos()
        if len(titulos) < len(self.videos):
            avisos.avisar(self.raiz, f"São {len(self.videos)} vídeos e só {len(titulos)} título(s). "
                          "Gere mais títulos ou escreva os que faltam.", "aviso")
            return
        try:
            datas = self.horarios_e_datas()
        except ValueError as erro:
            avisos.avisar(self.raiz, str(erro), "aviso")
            return
        quando = (f"agendados de {datas[0]:%d/%m/%Y %H:%M} até {datas[-1]:%d/%m/%Y %H:%M}" if datas
                  else "publicados na hora")
        apagar = "\nOs arquivos irão para a Lixeira depois de postados." if self.excluir.get() else ""
        if not messagebox.askyesno("Postar no YouTube", f"Postar {len(self.videos)} vídeo(s) no seu canal, {quando}?"
                                   f"{apagar}", parent=self.raiz):
            return
        tarefas = [(v, titulos[i], datas[i] if datas else None) for i, v in enumerate(self.videos)]
        self.modo_cancelar()
        self.thread = threading.Thread(target=self.postar_todos, args=(tarefas, self.excluir.get(),
                                                                         self.descricao.get("1.0", "end")), daemon=True)
        self.thread.start()

    def status(self, texto, fracao=None):
        self.na_tela(self.label.configure, text=texto, text_color=tema.TEXTO)
        if fracao is not None:
            self.na_tela(self.barra.set, fracao)

    def terminar(self, texto, erro=False):
        self.na_tela(self.label.configure, text=texto, text_color=tema.VERMELHO_TEXTO if erro else tema.VERDE_TEXTO)
        self.na_tela(self.modo_postar)
        self.na_tela(self.barra.set, 0)
        self.na_tela(self.recarregar)

    def recarregar(self):
        self.ler_videos()
        self.atualizar_previa()

    def registrar(self, video, titulo, quando):
        try:
            with open(REGISTRO, "a", encoding="utf-8") as f:
                publicacao = f"{quando:%d/%m/%Y %H:%M}" if quando else "na hora"
                f.write(f"{datetime.now():%d/%m/%Y %H:%M} | {os.path.basename(video)} | {publicacao} | {titulo}\n")
        except OSError:
            pass

    def postar_todos(self, tarefas, apagar, descricao):
        robo = robo_youtube.RoboYoutube(ao_status=self.status, cancelado=self.cancelado)
        feitos, total = 0, len(tarefas)
        try:
            robo.abrir()
            robo.entrar_no_estudio()
            for i, (video, titulo, quando) in enumerate(tarefas):
                self.status(f"Vídeo {i + 1} de {total}: {os.path.basename(video)}", feitos / total)
                robo.ao_status = lambda t, i=i: self.status(f"Vídeo {i + 1} de {total} — {t}", feitos / total)
                robo.postar(video, titulo, quando, descricao)
                feitos += 1
                self.registrar(video, titulo, quando)
                if apagar and not lixeira.enviar(video):
                    self.na_tela(avisos.avisar, self.raiz, f"Postei, mas não consegui apagar {os.path.basename(video)}.",
                                 "aviso")
                self.na_tela(avisos.avisar, self.raiz, f"{titulo[:60]} — postado ✓", "sucesso", segundos=3)
            self.terminar(f"✓ {feitos} vídeo(s) postado(s)")
            self.na_tela(avisos.avisar, self.raiz, f"{feitos} vídeo(s) enviados ao YouTube.", "sucesso", segundos=8)
        except robo_youtube.Cancelado:
            self.terminar(f"Cancelado — {feitos} de {total} postados. Os que faltam continuam na pasta.")
        except robo_youtube.ErroPostagem as erro:
            self.terminar(f"Parou no vídeo {feitos + 1}: {str(erro).splitlines()[0]}", erro=True)
            self.na_tela(avisos.avisar, self.raiz, f"Parou depois de {feitos} vídeo(s) postado(s).", "erro",
                         detalhes=str(erro))
        except Exception as erro:  # qualquer falha do navegador: o robô não pode deixar o botão travado
            self.terminar(f"Erro no navegador depois de {feitos} vídeo(s)", erro=True)
            self.na_tela(avisos.avisar, self.raiz, "O Chrome do robô deu erro.", "erro", detalhes=repr(erro))
        finally:
            robo.fechar()
