"""Página "Títulos": gera títulos aleatórios para vídeos de roda (do usuário jogando ou de outras pessoas)."""
import json
import os
import tkinter as tk
from datetime import date

import customtkinter as ctk

from . import avisos, tema, titulos
from .config import PASTA_SCRIPT

ARQUIVO = os.path.join(PASTA_SCRIPT, "Títulos salvo.json")  # guarda o seu nome, para não digitar toda vez
EU, OUTROS = "Eu jogando", "Outras pessoas jogando"
MAXIMO = 300  # títulos de uma vez


class PaginaTitulos:
    def __init__(self, pai, app):
        self.app = app
        self.raiz = pai.winfo_toplevel()
        self.janela = ctk.CTkFrame(pai, fg_color="transparent")
        self.atuais = []  # títulos mostrados
        self.criar_widgets()
        self.ao_trocar_modo()

    def criar_widgets(self):
        j = self.janela
        j.columnconfigure(0, weight=2, uniform="t")
        j.columnconfigure(1, weight=3, uniform="t")
        j.rowconfigure(0, weight=1)

        # --- Esquerda: dados do vídeo ---
        dados = tema.cartao(j, "Dados do vídeo")
        dados.grid(row=0, column=0, sticky="nsew", padx=(16, 8), pady=16)
        self.modo = ctk.CTkSegmentedButton(
            dados, values=[EU, OUTROS], command=lambda _: self.ao_trocar_modo(), height=34, corner_radius=8,
            fg_color=tema.CAMPO, selected_color=tema.AZUL[0], selected_hover_color=tema.AZUL[1],
            unselected_color=tema.CAMPO, unselected_hover_color=tema.CINZA[0], font=tema.fonte(12, True))
        self.modo.set(EU)
        self.modo.pack(fill=tk.X, padx=16, pady=(10, 4))

        self.estilo = ctk.CTkSegmentedButton(
            dados, values=list(titulos.ESTILOS), height=30, corner_radius=8, fg_color=tema.CAMPO,
            selected_color=tema.VERDE[0], selected_hover_color=tema.VERDE[1], unselected_color=tema.CAMPO,
            unselected_hover_color=tema.CINZA[0], font=tema.fonte(12, True))
        self.estilo.set(titulos.CAPOEIRA)
        self.estilo.pack(fill=tk.X, padx=16, pady=(4, 0))
        self.campo_nome = self.novo_campo(dados, "Seu nome (como aparece nos títulos)", "ex.: Gleidson")
        self.campo_parceiro = self.novo_campo(dados, "", "")
        self.rotulo_parceiro = self.campo_parceiro.rotulo
        self.campo_data = self.novo_campo(dados, "Data", "ex.: 10/12/2026")
        self.campo_data.insert(0, date.today().strftime("%d/%m/%Y"))
        for campo in (self.campo_nome, self.campo_parceiro, self.campo_data):
            campo.bind("<Return>", lambda e: self.gerar())
        try:
            with open(ARQUIVO, encoding="utf-8") as f:
                self.campo_nome.insert(0, json.load(f).get("nome", ""))
        except (OSError, ValueError, AttributeError):
            pass

        linha = ctk.CTkFrame(dados, fg_color="transparent")
        linha.pack(fill=tk.X, padx=16, pady=(14, 0))
        tema.rotulo(linha, "Quantidade de títulos", 12, suave=True).pack(side=tk.LEFT)
        self.quantidade = tema.campo(linha, width=80, justify="center")  # digite o número que quiser
        self.quantidade.insert(0, "10")
        self.quantidade.pack(side=tk.RIGHT)
        tema.botao(dados, "🎲  GERAR TÍTULOS", tema.AZUL, self.gerar, altura=46).pack(fill=tk.X, padx=16, pady=(16, 6))
        tema.rotulo(dados, "Clique de novo para sortear outros. Os campos de nomes podem ficar vazios.", 11,
                    suave=True, wraplength=300, justify="left").pack(anchor="w", padx=16, pady=(0, 14))

        # --- Direita: títulos gerados ---
        resultado = tema.cartao(j, "Títulos gerados")
        resultado.grid(row=0, column=1, sticky="nsew", padx=(8, 16), pady=16)
        topo = ctk.CTkFrame(resultado, fg_color="transparent")
        topo.pack(fill=tk.X, padx=16, pady=(8, 0))
        self.contagem = tema.rotulo(topo, "", 12, suave=True)
        self.contagem.pack(side=tk.LEFT)
        tema.botao(topo, "Copiar todos", tema.CINZA, self.copiar_todos, altura=30).pack(side=tk.RIGHT)
        tema.botao(topo, "Usar na postagem →", tema.VERDE, self.usar_na_postagem, altura=30).pack(
            side=tk.RIGHT, padx=(0, 8))
        self.lista = ctk.CTkScrollableFrame(resultado, fg_color="transparent")
        self.lista.pack(fill=tk.BOTH, expand=True, padx=8, pady=(6, 10))
        self.mostrar([])

    def novo_campo(self, pai, texto, dica):
        rotulo = tema.rotulo(pai, texto, 12, suave=True)
        rotulo.pack(anchor="w", padx=16, pady=(10, 2))
        campo = tema.campo(pai, placeholder_text=dica)
        campo.pack(fill=tk.X, padx=16)
        campo.rotulo = rotulo
        return campo

    def ao_trocar_modo(self):
        if self.modo.get() == EU:
            self.rotulo_parceiro.configure(text="Com quem você joga (ex.: Neto) — vazio se for só você")
            self.campo_parceiro.configure(placeholder_text="ex.: Neto")
        else:
            self.rotulo_parceiro.configure(text="Nomes de quem joga (opcional)")
            self.campo_parceiro.configure(placeholder_text="ex.: Neto e Léo")
        self.campo_nome.configure(state="normal" if self.modo.get() == EU else "disabled")

    # --- Gerar e copiar ---
    def gerar(self):
        eu = self.modo.get() == EU
        nome = self.campo_nome.get().strip() if eu else ""
        if eu and not nome:
            avisos.avisar(self.raiz, "Digite o seu nome para gerar os títulos do seu jogo.", "aviso")
            return
        data = self.campo_data.get().strip()
        if not data:
            avisos.avisar(self.raiz, "Digite a data do vídeo.", "aviso")
            return
        if eu:
            self.salvar_nome(nome)
        try:
            qtd = int(self.quantidade.get().strip())
            if not 1 <= qtd <= MAXIMO:
                raise ValueError
        except ValueError:
            avisos.avisar(self.raiz, f"Digite a quantidade de títulos (de 1 a {MAXIMO}).", "aviso")
            return
        parceiro, estilo = self.campo_parceiro.get(), self.estilo.get()
        self.mostrar(titulos.gerar(qtd, data, nome, parceiro, estilo))
        limite = titulos.capacidade(data, nome, parceiro, estilo)
        if qtd > limite:
            avisos.avisar(self.raiz, f"Só existem {limite} títulos diferentes para esse tipo de vídeo: a partir daí "
                          "eles se repetem. Mude a data ou os nomes para ter outros.", "aviso", segundos=9)

    def salvar_nome(self, nome):
        try:
            with open(ARQUIVO, "w", encoding="utf-8") as f:
                json.dump({"nome": nome}, f, ensure_ascii=False)
        except OSError:
            pass

    def mostrar(self, lista):
        self.atuais = lista
        for filho in self.lista.winfo_children():
            filho.destroy()
        self.contagem.configure(text=f"{len(lista)} título(s)" if lista else "")
        if not lista:
            tema.rotulo(self.lista, "Preencha os dados e clique em Gerar títulos.", 12, suave=True).pack(pady=30)
            return
        for titulo in lista:
            linha = ctk.CTkFrame(self.lista, fg_color=tema.CAMPO, corner_radius=8)
            linha.pack(fill=tk.X, pady=3)
            tema.botao(linha, "Copiar", tema.CINZA, lambda t=titulo: self.copiar(t), altura=30, width=70).pack(
                side=tk.RIGHT, padx=8, pady=6)
            tamanho = len(titulo)
            cor = tema.VERMELHO_TEXTO if tamanho > titulos.LIMITE_YOUTUBE else tema.SUAVE
            ctk.CTkLabel(linha, text=str(tamanho), font=tema.fonte(10), text_color=cor, width=26).pack(
                side=tk.RIGHT)
            ctk.CTkLabel(linha, text=titulo, font=tema.fonte(13), text_color=tema.TEXTO, anchor="w",
                         justify="left", wraplength=440).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=12, pady=8)

    def copiar(self, texto, mensagem="Título copiado ✓"):
        self.raiz.clipboard_clear()
        self.raiz.clipboard_append(texto)
        self.raiz.update()  # o texto continua na área de transferência mesmo se o app fechar
        avisos.avisar(self.raiz, mensagem, "sucesso", segundos=1.8)

    def copiar_todos(self):
        if self.atuais:
            self.copiar("\n".join(self.atuais), f"{len(self.atuais)} títulos copiados ✓")

    def usar_na_postagem(self):
        if self.atuais:
            self.app.titulos_para_postagem(list(self.atuais))
        else:
            avisos.avisar(self.raiz, "Gere os títulos primeiro.", "aviso")

    def encerrar(self):
        return True
