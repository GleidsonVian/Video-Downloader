"""Card "Vinhetas (logo)": abertura e encerramento, usados na montagem e (opcionalmente) em cada corte."""
import os
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk

from . import tema
from .config import EXT_IMAGEM, EXT_VIDEO, PASTA_SCRIPT, PASTA_VINHETAS


class SeletorVinheta(ctk.CTkFrame):
    """Escolha de uma vinheta (imagem ou vídeo) entre os arquivos da pasta Vinhetas/, ou de qualquer lugar"""
    NENHUMA = "Nenhuma"

    def __init__(self, pai, titulo):
        super().__init__(pai, fg_color="transparent")
        self.arquivos = {}  # nome mostrado -> caminho
        self.escolha = tk.StringVar(value=self.NENHUMA)
        tema.rotulo(self, titulo, 12, suave=True, width=84, anchor="w").pack(side=tk.LEFT)
        self.menu = tema.menu(self, [self.NENHUMA], self.escolha, largura=190)
        self.menu.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tema.botao(self, "…", tema.CINZA, self.procurar, altura=34, width=40).pack(side=tk.LEFT, padx=(6, 0))
        self.atualizar()

    def atualizar(self):
        """Relê a pasta Vinhetas/ (a escolha atual é mantida se o arquivo ainda existir)"""
        if os.path.isdir(PASTA_VINHETAS):
            for nome in sorted(os.listdir(PASTA_VINHETAS)):
                if nome.lower().endswith(EXT_IMAGEM + EXT_VIDEO):
                    self.arquivos[nome] = os.path.join(PASTA_VINHETAS, nome)
        self.arquivos = {n: c for n, c in self.arquivos.items() if os.path.exists(c)}
        self.menu.configure(values=[self.NENHUMA] + list(self.arquivos))
        if self.escolha.get() not in self.arquivos:
            self.escolha.set(self.NENHUMA)

    def procurar(self):
        caminho = filedialog.askopenfilename(
            title="Escolha a vinheta (imagem ou vídeo)",
            initialdir=PASTA_VINHETAS if os.path.isdir(PASTA_VINHETAS) else PASTA_SCRIPT,
            filetypes=[("Imagem ou vídeo", " ".join("*" + e for e in EXT_IMAGEM + EXT_VIDEO)), ("Todos", "*.*")])
        if caminho:
            self.arquivos[os.path.basename(caminho)] = os.path.normpath(caminho)
            self.atualizar()
            self.escolha.set(os.path.basename(caminho))

    def definir(self, caminho):
        """Escolhe um arquivo (se ele ainda existir); senão fica em 'Nenhuma'"""
        if caminho and os.path.exists(caminho):
            self.arquivos[os.path.basename(caminho)] = os.path.normpath(caminho)
            self.atualizar()
            self.escolha.set(os.path.basename(caminho))

    def caminho(self):
        """Arquivo escolhido, ou None se for 'Nenhuma'"""
        return self.arquivos.get(self.escolha.get())


class PainelVinhetas(ctk.CTkFrame):
    def __init__(self, pai):
        super().__init__(pai, fg_color=tema.CARTAO, corner_radius=14, border_width=1, border_color=tema.BORDA)
        tema.rotulo(self, "VINHETAS (LOGO)", 11, True, suave=True).pack(anchor="w", padx=16, pady=(12, 0))
        self.abertura = SeletorVinheta(self, "Abertura")
        self.abertura.pack(fill=tk.X, padx=16, pady=(8, 0))
        self.encerramento = SeletorVinheta(self, "Encerramento")
        self.encerramento.pack(fill=tk.X, padx=16, pady=(6, 0))
        linha = ctk.CTkFrame(self, fg_color="transparent")
        linha.pack(fill=tk.X, padx=16, pady=(6, 0))
        tema.rotulo(linha, "Imagem fica na tela por", 12, suave=True).pack(side=tk.LEFT)
        self.segundos_imagem = tema.campo(linha, width=48, justify="center")
        self.segundos_imagem.insert(0, "3")
        self.segundos_imagem.pack(side=tk.LEFT, padx=6)
        tema.rotulo(linha, "segundos", 12, suave=True).pack(side=tk.LEFT)

        self.em_cada_corte = tk.BooleanVar(value=False)
        tema.chave(self, "Colocar em cada corte gerado", self.em_cada_corte).pack(anchor="w", padx=16, pady=(10, 0))
        tema.rotulo(self, "Cada corte ganha a abertura no início e o encerramento no fim. Na montagem, elas "
                    "ficam no começo e no fim do vídeo final.", 11, suave=True, wraplength=300, justify="left").pack(
            anchor="w", padx=16, pady=(4, 12))

    def atualizar(self):
        """Relê a pasta Vinhetas/ (chamado de tempos em tempos, para achar arquivos colocados depois)"""
        self.abertura.atualizar()
        self.encerramento.atualizar()

    def estado(self):
        return {"abertura": self.abertura.caminho(), "encerramento": self.encerramento.caminho(),
                "segundos": self.segundos_imagem.get(), "em_cada_corte": self.em_cada_corte.get()}

    def restaurar(self, dados):
        self.abertura.definir(dados.get("abertura"))
        self.encerramento.definir(dados.get("encerramento"))
        self.segundos_imagem.delete(0, tk.END)
        self.segundos_imagem.insert(0, dados.get("segundos", "3"))
        self.em_cada_corte.set(dados.get("em_cada_corte", False))

    def segundos_da_imagem(self):
        """Quanto tempo uma imagem fica na tela (1 a 15 s; 3 s se o campo estiver inválido)"""
        try:
            return min(max(float(self.segundos_imagem.get().replace(",", ".")), 1.0), 15.0)
        except ValueError:
            return 3.0

    def opcoes(self):
        """{'abertura', 'encerramento' (arquivo ou None), 'duracao_imagem' (s), 'em_cada_corte' (bool)}"""
        return {"abertura": self.abertura.caminho(), "encerramento": self.encerramento.caminho(),
                "duracao_imagem": self.segundos_da_imagem(), "em_cada_corte": self.em_cada_corte.get()}
