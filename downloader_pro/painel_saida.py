"""Card "Saída": limite do WhatsApp, volume, placa de vídeo, cortes em paralelo e retomada do lote."""
import tkinter as tk

import customtkinter as ctk

from . import tema
from .formatos import FORMATOS, LIMITE_SHORTS

PARALELOS = ["1", "2", "3", "4"]


class PainelSaida(ctk.CTkFrame):
    def __init__(self, pai):
        super().__init__(pai, fg_color=tema.CARTAO, corner_radius=14, border_width=1, border_color=tema.BORDA)
        tema.rotulo(self, "SAÍDA", 11, True, suave=True).pack(anchor="w", padx=16, pady=(12, 0))
        self.whatsapp = tk.BooleanVar(value=True)
        self.volume = tk.BooleanVar(value=True)
        # Desligada por padrão: o ganho é pequeno com o equilíbrio de volume ligado e o arquivo sai maior
        self.gpu = tk.BooleanVar(value=False)
        self.retomar = tk.BooleanVar(value=True)
        tema.chave(self, "Caber no WhatsApp (até 180 MB)", self.whatsapp).pack(anchor="w", padx=16, pady=(8, 0))
        tema.chave(self, "Equilibrar volume do áudio", self.volume).pack(anchor="w", padx=16, pady=(8, 0))
        self.check_gpu = tema.chave(self, "Usar placa de vídeo (mais rápido)", self.gpu)
        self.check_gpu.pack(anchor="w", padx=16, pady=(8, 0))
        linha_formato = ctk.CTkFrame(self, fg_color="transparent")
        linha_formato.pack(fill=tk.X, padx=16, pady=(10, 0))
        tema.rotulo(linha_formato, "Formato", 12, suave=True).pack(side=tk.LEFT)
        self.formato_menu = tema.menu(linha_formato, list(FORMATOS), largura=230)
        self.formato_menu.set("Original (horizontal)")
        self.formato_menu.pack(side=tk.RIGHT)
        tema.rotulo(self, f"YouTube Shorts, Reels e Status pedem vídeo vertical (9:16). No Shorts, até "
                    f"{LIMITE_SHORTS // 60} minutos.", 11, suave=True, wraplength=300, justify="left").pack(
            anchor="w", padx=16, pady=(2, 0))
        tema.chave(self, "Pular cortes já gerados (retomar)", self.retomar).pack(anchor="w", padx=16, pady=(8, 0))
        tema.rotulo(self, "Se o lote parar no meio, é só gerar de novo: só faltam os que não ficaram prontos.", 11,
                    suave=True, wraplength=300, justify="left").pack(anchor="w", padx=16, pady=(2, 0))
        linha = ctk.CTkFrame(self, fg_color="transparent")
        linha.pack(fill=tk.X, padx=16, pady=(10, 14))
        tema.rotulo(linha, "Cortes ao mesmo tempo", 12, suave=True).pack(side=tk.LEFT)
        self.paralelos_menu = tema.menu(linha, PARALELOS, largura=70)
        self.paralelos_menu.set("2")
        self.paralelos_menu.pack(side=tk.RIGHT)

    def opcoes(self):
        """Opções de saída que vão para o ffmpeg"""
        return dict(limitar_whatsapp=self.whatsapp.get(), equilibrar_volume=self.volume.get(), usar_gpu=self.gpu.get(),
                    formato=FORMATOS[self.formato_menu.get()])

    def estado(self):
        return {"whatsapp": self.whatsapp.get(), "volume": self.volume.get(), "gpu": self.gpu.get(),
                "retomar": self.retomar.get(), "paralelos": self.paralelos_menu.get(),
                "formato": self.formato_menu.get()}

    def restaurar(self, dados):
        self.whatsapp.set(dados.get("whatsapp", True))
        self.volume.set(dados.get("volume", True))
        self.gpu.set(dados.get("gpu", False))
        self.retomar.set(dados.get("retomar", True))
        if dados.get("formato") in FORMATOS:
            self.formato_menu.set(dados["formato"])
        if dados.get("paralelos") in PARALELOS:
            self.paralelos_menu.set(dados["paralelos"])

    def paralelos(self):
        return int(self.paralelos_menu.get())

    def sem_placa(self):
        """Placa AMD não encontrada: desliga a opção"""
        self.gpu.set(False)
        self.check_gpu.configure(state="disabled", text="Placa de vídeo AMD não detectada")
