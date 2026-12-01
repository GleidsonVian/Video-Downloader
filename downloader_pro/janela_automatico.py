"""Janela "Cortes automáticos": cria várias linhas de corte de uma vez (partes iguais ou momentos fortes)."""
import os
import threading
import tkinter as tk

import customtkinter as ctk

from . import automatico, avisos, tema
from .midia import info_midia
from .sistema import agendar, encerrar_processo
from .tempos import formatar_duracao, tempo_curto

MODOS = {"Partes iguais": "partes", "Momentos fortes": "fortes"}
TAMANHOS = {"30 s": 30, "1 min": 60, "2 min": 120, "3 min": 180, "5 min": 300, "10 min": 600}
DURACOES = {"15 s": 15, "30 s": 30, "45 s": 45, "1 min": 60, "2 min": 120}
QUANTIDADES = ["5", "8", "10", "15", "20", "30"]
LIMITE = 300  # mais linhas que isso deixam a lista pesada


class JanelaAutomatico:
    def __init__(self, janela_pai, video, lista):
        """video: arquivo a cortar; lista: a ListaCortes do editor, que recebe os cortes criados"""
        self.janela_pai = janela_pai
        self.video = video
        self.lista = lista
        self.energia = None   # volume (dB) de cada segundo, depois da análise
        self.processo = None  # análise em andamento (para cancelar ao fechar)
        self.duracao = info_midia(video)["duracao"]
        self.modo = "partes"

        self.janela = ctk.CTkToplevel(janela_pai, fg_color=tema.FUNDO)
        self.janela.title("Cortes automáticos")
        self.janela.geometry("520x560")
        self.janela.minsize(480, 520)
        self.janela.transient(janela_pai)
        tema.aplicar_icone(self.janela)
        self.janela.protocol("WM_DELETE_WINDOW", self.fechar)
        self.criar_widgets()
        self.atualizar()
        self.janela.after(150, self.janela.focus_force)

    def criar_widgets(self):
        j = self.janela
        tema.rotulo(j, "Cortes automáticos", 18, True).pack(anchor="w", padx=20, pady=(16, 0))
        tema.rotulo(j, f"{os.path.basename(self.video)}  ·  {formatar_duracao(self.duracao)}", 12, suave=True,
                    wraplength=470, justify="left").pack(anchor="w", padx=20)

        self.seletor = ctk.CTkSegmentedButton(
            j, values=list(MODOS), command=self.escolheu_modo, height=36, corner_radius=8, fg_color=tema.CAMPO,
            selected_color=tema.ROXO[0], selected_hover_color=tema.ROXO[1], unselected_color=tema.CAMPO,
            unselected_hover_color=tema.CINZA[0], font=tema.fonte(13, True))
        self.seletor.set("Partes iguais")
        self.seletor.pack(fill=tk.X, padx=20, pady=(14, 0))

        self.corpo = tema.cartao(j)
        self.corpo.pack(fill=tk.BOTH, expand=True, padx=20, pady=12)

        # --- Partes iguais ---
        self.quadro_partes = ctk.CTkFrame(self.corpo, fg_color="transparent")
        tema.rotulo(self.quadro_partes, "Divide o vídeo inteiro em partes do mesmo tamanho.", 12, suave=True,
                    wraplength=440, justify="left").pack(anchor="w", pady=(0, 8))
        linha = ctk.CTkFrame(self.quadro_partes, fg_color="transparent")
        linha.pack(fill=tk.X)
        tema.rotulo(linha, "Tamanho de cada parte", 13).pack(side=tk.LEFT)
        self.tamanho = tema.menu(linha, list(TAMANHOS), comando=lambda _: self.atualizar(), largura=110)
        self.tamanho.set("1 min")
        self.tamanho.pack(side=tk.RIGHT)
        self.descartar = tk.BooleanVar(value=True)
        tema.chave(self.quadro_partes, "Descartar a última parte se for menor que a metade", self.descartar,
                   self.atualizar).pack(anchor="w", pady=(12, 0))

        # --- Momentos fortes ---
        self.quadro_fortes = ctk.CTkFrame(self.corpo, fg_color="transparent")
        tema.rotulo(self.quadro_fortes, "Analisa o áudio da aula e escolhe os trechos mais animados (palmas, "
                    "berimbau, a roda esquentando).", 12, suave=True, wraplength=440, justify="left").pack(
            anchor="w", pady=(0, 8))
        for rotulo, valores, atributo, padrao in (("Quantos cortes", QUANTIDADES, "quantidade", "10"),
                                                   ("Duração de cada um", list(DURACOES), "duracao_corte", "30 s")):
            linha = ctk.CTkFrame(self.quadro_fortes, fg_color="transparent")
            linha.pack(fill=tk.X, pady=3)
            tema.rotulo(linha, rotulo, 13).pack(side=tk.LEFT)
            menu = tema.menu(linha, valores, comando=lambda _: self.atualizar(), largura=110)
            menu.set(padrao)
            menu.pack(side=tk.RIGHT)
            setattr(self, atributo, menu)
        self.btn_analisar = tema.botao(self.quadro_fortes, "🔍  Analisar o áudio", tema.ROXO, self.analisar, altura=40)
        self.btn_analisar.pack(fill=tk.X, pady=(12, 0))
        self.barra = tema.barra_progresso(self.quadro_fortes, tema.ROXO)
        self.barra.pack(fill=tk.X, pady=(10, 0))

        # --- Resultado ---
        self.resumo = tema.rotulo(self.corpo, "", 13, True, wraplength=440, justify="left", anchor="w")
        self.resumo.pack(side=tk.BOTTOM, anchor="w", fill=tk.X, pady=(10, 0))
        self.detalhe = tema.rotulo(self.corpo, "", 11, suave=True, wraplength=440, justify="left", anchor="w")
        self.detalhe.pack(side=tk.BOTTOM, anchor="w", fill=tk.X)

        self.substituir = tk.BooleanVar(value=False)
        tema.chave(j, "Apagar os cortes que já estão na lista", self.substituir).pack(anchor="w", padx=24)
        botoes = ctk.CTkFrame(j, fg_color="transparent")
        botoes.pack(fill=tk.X, padx=20, pady=14)
        tema.botao(botoes, "Cancelar", tema.CINZA, self.fechar, altura=42).pack(side=tk.RIGHT)
        self.btn_criar = tema.botao(botoes, "Criar cortes", tema.AZUL, self.criar, altura=42)
        self.btn_criar.pack(side=tk.RIGHT, padx=(0, 8))

    # --- Modo e previsão ---
    def escolheu_modo(self, nome):
        self.modo = MODOS[nome]
        self.atualizar()

    def previstos(self):
        """[(início, fim)] que seriam criados com as opções atuais (vazio se ainda não dá para saber)"""
        if self.modo == "partes":
            return automatico.dividir_em_partes(self.duracao, TAMANHOS[self.tamanho.get()], self.descartar.get())
        if self.energia is None:
            return []
        return automatico.escolher_destaques(self.energia, int(self.quantidade.get()),
                                             DURACOES[self.duracao_corte.get()])

    def atualizar(self):
        partes = self.modo == "partes"
        if partes:
            self.quadro_fortes.pack_forget()
            self.quadro_partes.pack(fill=tk.X)
        else:
            self.quadro_partes.pack_forget()
            self.quadro_fortes.pack(fill=tk.X)
        previstos = self.previstos()
        n = len(previstos)
        if partes:
            ultimo = previstos[-1][1] - previstos[-1][0] if previstos else 0
            self.resumo.configure(text=f"Vão ser criados {n} corte(s)" if n else "Nenhum corte para criar",
                                  text_color=tema.TEXTO)
            self.detalhe.configure(text=f"O último tem {formatar_duracao(ultimo)}." if n > 1 else "")
        elif self.energia is None:
            self.resumo.configure(text="Clique em \"Analisar o áudio\" para começar.", text_color=tema.SUAVE)
            self.detalhe.configure(text="Leva alguns segundos (uns 10 s numa aula de 40 minutos).")
        else:
            pedidos = int(self.quantidade.get())
            self.resumo.configure(text=f"Achei {n} momento(s) forte(s)", text_color=tema.TEXTO)
            horas = ", ".join(tempo_curto(i) for i, _ in previstos[:8]) + ("…" if n > 8 else "")
            aviso = f"Só couberam {n} de {pedidos} sem se sobrepor. " if 0 < n < pedidos else ""
            self.detalhe.configure(text=f"{aviso}Começam em: {horas}" if n else "Tente cortes mais curtos.")
        excesso = n > LIMITE
        if excesso:
            self.resumo.configure(text=f"{n} cortes é demais (o máximo é {LIMITE}): escolha partes maiores",
                                  text_color=tema.AMARELO)
        self.btn_criar.configure(state="normal" if 0 < n <= LIMITE else "disabled")

    # --- Análise do áudio ---
    def analisar(self):
        self.btn_analisar.configure(state="disabled", text="Analisando…")
        self.barra.set(0)
        threading.Thread(target=self.rodar_analise, daemon=True).start()

    def rodar_analise(self):
        try:
            energia = automatico.energia_por_segundo(
                self.video, self.duracao, ao_progresso=lambda f: agendar(self.janela, self.barra.set, f),
                ao_iniciar=lambda p: setattr(self, "processo", p))
            self.energia = energia
            agendar(self.janela, self.barra.set, 1.0)
        except RuntimeError as erro:
            agendar(self.janela, avisos.avisar, self.janela, str(erro).split("\n")[0], "erro", detalhes=str(erro))
        finally:
            agendar(self.janela, self.btn_analisar.configure, state="normal", text="🔍  Analisar de novo")
            agendar(self.janela, self.atualizar)

    # --- Criar ---
    def nomes_livres(self, prefixo, quantidade):
        """Nomes 'Parte 01', 'Parte 02'... que não repetem os da lista nem os de cortes já gravados"""
        usados = self.lista.nomes_na_lista() | {n.lower() for n in self.lista.nomes_existentes()}
        largura = max(2, len(str(quantidade)))
        nomes = []
        for i in range(1, quantidade + 1):
            nome = f"{prefixo} {i:0{largura}d}"
            extra = 2
            while nome.lower() in usados:
                nome, extra = f"{prefixo} {i:0{largura}d} ({extra})", extra + 1
            usados.add(nome.lower())
            nomes.append(nome)
        return nomes

    def criar(self):
        previstos = self.previstos()
        if not previstos:
            return
        prefixo = "Parte" if self.modo == "partes" else "Destaque"
        nomes = self.nomes_livres(prefixo, len(previstos))
        janela_pai = self.janela_pai  # a janela de cortes automáticos fecha já; o aviso sai quando a lista terminar
        self.lista.adicionar_cortes(
            [(i, f, nome) for (i, f), nome in zip(previstos, nomes)], substituir=self.substituir.get(),
            ao_terminar=lambda n: avisos.avisar(janela_pai, f"{n} cortes criados. Confira a lista e clique em Gerar.",
                                                "sucesso", segundos=7))
        self.fechar()

    def fechar(self):
        if self.processo is not None:
            encerrar_processo(self.processo)  # cancela a análise, se ainda estiver rodando
        self.janela.destroy()
