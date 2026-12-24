"""Janela principal: menu lateral (Baixar, Editar, Biblioteca) e a página escolhida ao lado."""
import os
import tkinter as tk

import customtkinter as ctk

from . import avisos, projeto, tema
from .biblioteca import JanelaBiblioteca
from .editor import JanelaEditor
from .pagina_baixar import PaginaBaixar
from .pagina_converter import PaginaConverter
from .pagina_postar import PaginaPostar
from .pagina_titulos import PaginaTitulos
from .sistema import agendar, encerrar_processo

# nome interno -> (texto do botão, atalho)
MENU = {"baixar": ("⬇   Baixar", "1"), "editor": ("✂   Editar", "2"), "biblioteca": ("📚   Biblioteca", "3"),
        "converter": ("🔄   Converter", "4"), "titulos": ("🏷   Títulos", "5"),
        "postar": ("🚀   Postar", "6")}


class JanelaPrincipal:
    def __init__(self, root):
        self.root = root
        self.root.title("Downloader Pro")
        self.root.geometry("1240x860")
        self.root.minsize(1120, 740)
        self.root.configure(fg_color=tema.FUNDO)
        tema.aplicar_icone(self.root)
        self.paginas = {}       # nome -> página já criada (editor e biblioteca só nascem na 1ª visita)
        self.pagina_atual = None
        self.botoes = {}
        self.video_pendente = None  # vídeo baixado/escolhido antes de o editor existir
        self.nome_do_video = ""
        self.processos = {}  # processos externos em andamento ("download", "corte"), para encerrar ao fechar
        self.root.protocol("WM_DELETE_WINDOW", self.ao_fechar)
        self.criar_menu()
        self.conteudo = ctk.CTkFrame(self.root, fg_color="transparent")
        self.conteudo.grid(row=0, column=1, sticky="nsew")
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)
        for nome, (_, atalho) in MENU.items():
            self.root.bind(f"<Control-Key-{atalho}>", lambda e, n=nome: self.ir_para(n))
        self.ir_para("baixar")

    # --- Menu lateral ---
    def criar_menu(self):
        lateral = ctk.CTkFrame(self.root, fg_color=tema.CARTAO, corner_radius=0, width=210)
        lateral.grid(row=0, column=0, sticky="ns")
        lateral.grid_propagate(False)
        lateral.pack_propagate(False)
        tema.rotulo(lateral, "Downloader", 20, True).pack(anchor="w", padx=22, pady=(26, 0))
        tema.rotulo(lateral, "Pro", 20, True).pack(anchor="w", padx=22)
        ctk.CTkFrame(lateral, height=1, fg_color=tema.BORDA).pack(fill=tk.X, padx=18, pady=(18, 14))
        for nome, (texto, atalho) in MENU.items():
            botao = ctk.CTkButton(lateral, text=texto, anchor="w", height=46, corner_radius=10, fg_color="transparent",
                                  hover_color=tema.CINZA[0], text_color=tema.SUAVE, font=tema.fonte(14, True),
                                  command=lambda n=nome: self.ir_para(n))
            botao.pack(fill=tk.X, padx=12, pady=2)
            self.botoes[nome] = botao
        # Embaixo: o vídeo aberto no editor e as teclas de atalho
        tema.rotulo(lateral, "Ctrl+1 a Ctrl+6 trocam de página", 10, suave=True, wraplength=170,
                    justify="left").pack(side=tk.BOTTOM, anchor="w", padx=22, pady=(0, 18))
        self.video_menu = tema.rotulo(lateral, "Nenhum vídeo aberto", 11, suave=True, wraplength=170, justify="left")
        self.video_menu.pack(side=tk.BOTTOM, anchor="w", padx=22, pady=(0, 10))
        tema.rotulo(lateral, "VÍDEO NO EDITOR", 10, True, suave=True).pack(side=tk.BOTTOM, anchor="w", padx=22)

    def criar_pagina(self, nome):
        if nome == "baixar":
            return PaginaBaixar(self.conteudo, self)
        if nome == "editor":
            editor = JanelaEditor(self.conteudo, lambda p: self.processos.__setitem__("corte", p),
                                  ao_escolher_video=self.video_escolhido)
            salvo = projeto.carregar()
            # Se outro vídeo acabou de ser baixado/escolhido, os tempos salvos eram de outro vídeo: só as opções voltam
            mesmo_video = not self.video_pendente or (salvo or {}).get("video") == self.video_pendente
            editor.iniciar_projeto(salvo, com_cortes=mesmo_video)
            if self.video_pendente:
                editor.selecionar_video(self.video_pendente)
                self.video_pendente = None
            return editor
        if nome == "converter":
            return PaginaConverter(self.conteudo, self)
        if nome == "titulos":
            return PaginaTitulos(self.conteudo, self)
        if nome == "postar":
            return PaginaPostar(self.conteudo, self)
        return JanelaBiblioteca(self.conteudo, self.editar_video)

    def ir_para(self, nome):
        """Mostra a página (criando-a na primeira vez) e destaca o botão dela no menu"""
        if nome not in self.paginas:
            self.paginas[nome] = self.criar_pagina(nome)
        if self.pagina_atual:
            self.paginas[self.pagina_atual].janela.pack_forget()
        self.pagina_atual = nome
        margem = 18 if nome == "biblioteca" else 0
        self.paginas[nome].janela.pack(fill=tk.BOTH, expand=True, padx=margem, pady=(margem, 0))
        for n, botao in self.botoes.items():
            ativo = n == nome
            botao.configure(fg_color=tema.AZUL[0] if ativo else "transparent",
                            text_color=tema.TEXTO if ativo else tema.SUAVE)
        if nome == "biblioteca":
            self.paginas[nome].atualizar()
        avisos.reposicionar(self.root)  # páginas novas nascem por cima dos avisos: traz os avisos de volta

    def na_tela(self, funcao, *args, **kwargs):
        agendar(self.root, funcao, *args, **kwargs)

    def ao_fechar(self):
        for nome in ("editor", "converter", "postar"):  # confirma se há cortes ou conversões em andamento
            pagina = self.paginas.get(nome)
            if pagina and not pagina.encerrar():
                return
        for processo in self.processos.values():
            encerrar_processo(processo)
        self.root.destroy()

    # --- Vídeo e música que chegam de outras páginas ---
    def titulos_para_postagem(self, lista):
        """Leva os títulos gerados na página Títulos para a página Postar"""
        if "postar" not in self.paginas:
            self.paginas["postar"] = self.criar_pagina("postar")
        self.paginas["postar"].receber_titulos(lista)
        self.ir_para("postar")

    def video_escolhido(self, nome):
        self.nome_do_video = nome
        self.video_menu.configure(text=nome, text_color=tema.TEXTO)

    def video_baixado(self, caminho):
        """Um vídeo acabou de ser baixado: já fica carregado no editor (sem trocar de página)"""
        self.carregar_no_editor(caminho)
        self.atualizar_biblioteca()

    def carregar_no_editor(self, caminho):
        editor = self.paginas.get("editor")
        if editor:
            editor.selecionar_video(caminho)
        else:
            self.video_pendente = caminho
            self.video_escolhido(os.path.splitext(os.path.basename(caminho))[0])

    def editar_ultimo_baixado(self):
        self.ir_para("editor")

    def editar_video(self, caminho):
        """Abre o editor com um vídeo específico (usado pela biblioteca)"""
        self.carregar_no_editor(caminho)
        self.ir_para("editor")

    def atualizar_biblioteca(self):
        biblioteca = self.paginas.get("biblioteca")
        if biblioteca:
            biblioteca.atualizar()

    def musica_baixada(self, caminho):
        editor = self.paginas.get("editor")
        if editor:
            editor.painel_audio.atualizar_musicas(caminho)
        self.atualizar_biblioteca()
