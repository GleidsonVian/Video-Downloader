"""Avisos discretos no canto da janela, no lugar de caixas de mensagem que travam a tela até clicar em OK."""
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from . import tema

# tipo -> (cor, ícone, segundos na tela; 0 = fica até você fechar)
TIPOS = {
    "info": (tema.AZUL[0], "ℹ", 4),
    "sucesso": (tema.VERDE[0], "✓", 4),
    "aviso": (tema.AMARELO, "⚠", 7),
    "erro": (tema.VERMELHO[0], "✕", 0),
}
MAXIMO = 4  # quantos avisos ficam empilhados ao mesmo tempo (os mais antigos saem primeiro)
MARGEM = 16
ESPACO = 8


def avisos_ativos(janela):
    """Avisos ainda na tela desta janela, do mais antigo ao mais novo"""
    ativos = [a for a in getattr(janela, "_avisos_ativos", []) if a.winfo_exists()]
    janela._avisos_ativos = ativos
    return ativos


def reposicionar(janela):
    """Empilha os avisos no canto inferior direito, o mais novo embaixo. Cada aviso é colocado sozinho (sem um
    quadro em volta), para não esconder nada da tela por trás dele."""
    y = MARGEM
    for aviso in reversed(avisos_ativos(janela)):
        aviso.place(relx=1.0, rely=1.0, anchor="se", x=-MARGEM, y=-y)
        aviso.lift()
        aviso.update_idletasks()
        y += aviso.winfo_reqheight() + ESPACO


def fechar(aviso):
    try:
        janela = aviso.master
        if aviso.winfo_exists():
            aviso.destroy()
        reposicionar(janela)
    except tk.TclError:
        pass


def avisar(janela, texto, tipo="info", detalhes=None, segundos=None):
    """Mostra um aviso no canto da janela.

    tipo: "info", "sucesso", "aviso" ou "erro". 'detalhes' (texto longo) ganha um botão "Detalhes" que abre
    a mensagem completa. 'segundos' troca o tempo na tela (0 = até fechar). Pode ser chamado de qualquer
    janela (principal, editor, biblioteca...) e nunca levanta erro se a janela já foi fechada.
    """
    try:
        cor, icone, padrao = TIPOS[tipo]
        tempo = padrao if segundos is None else segundos
        ativos = avisos_ativos(janela)
        for antigo in ativos[:max(len(ativos) - MAXIMO + 1, 0)]:
            antigo.destroy()

        aviso = ctk.CTkFrame(janela, fg_color=tema.CARTAO, corner_radius=12, border_width=1, border_color=cor)
        marca = tema.rotulo(aviso, icone, 16, True, width=24)
        marca.configure(text_color=cor)
        marca.pack(side=tk.LEFT, padx=(12, 0), pady=10)
        texto_aviso = tema.rotulo(aviso, texto, 12, wraplength=300, justify="left", anchor="w")
        texto_aviso.pack(side=tk.LEFT, padx=(6, 6), pady=10)
        tema.botao_pequeno(aviso, "✕", lambda: fechar(aviso), 26, cor_texto=tema.SUAVE).pack(
            side=tk.RIGHT, padx=(0, 6))
        if detalhes:
            tema.botao_pequeno(aviso, "Detalhes", lambda: messagebox.showerror(
                "Detalhes", detalhes, parent=janela), 70, cor_texto=cor).pack(side=tk.RIGHT)
        else:  # clicar no texto também fecha (os erros com detalhes ficam, para o usuário poder reler)
            texto_aviso.bind("<Button-1>", lambda e: fechar(aviso))
        janela._avisos_ativos = avisos_ativos(janela) + [aviso]
        reposicionar(janela)
        if tempo:
            janela.after(int(tempo * 1000), lambda: fechar(aviso))
    except (tk.TclError, RuntimeError):
        pass  # a janela já foi fechada: o aviso simplesmente não aparece
