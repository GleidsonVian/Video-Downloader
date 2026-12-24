"""Página "Converter": converte vídeos do PC (ou cortes já gerados) para outro formato, vários ao mesmo tempo."""
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import avisos, cortes, lote, tema
from .arquivos import abrir_pasta
from .config import EXT_VIDEO, PASTA_CORTES, PASTA_SCRIPT, PASTA_VIDEOS
from .formatos import LIMITE_SHORTS
from .lista_arquivos import ListaArquivos
from .midia import info_midia
from .painel_saida import PainelSaida
from .seletor import SeletorCortes
from .sistema import agendar, encerrar_processo

PASTA_SAIDA = os.path.join(PASTA_CORTES, "Convertidos")


class PaginaConverter:
    def __init__(self, pai, app):
        self.app = app
        self.raiz = pai.winfo_toplevel()
        self.cancelado = threading.Event()
        self.processos = {}  # ffmpeg em andamento (vários, quando a conversão é em paralelo)
        self.janela = ctk.CTkFrame(pai, fg_color="transparent")
        self.criar_widgets()

    def criar_widgets(self):
        j = self.janela
        j.columnconfigure(0, weight=3)
        j.columnconfigure(1, weight=2)
        j.rowconfigure(0, weight=1)
        esquerda = ctk.CTkFrame(j, fg_color="transparent")
        esquerda.grid(row=0, column=0, sticky="nsew", padx=(16, 8), pady=(16, 8))
        direita = ctk.CTkScrollableFrame(j, fg_color="transparent")
        direita.grid(row=0, column=1, sticky="nsew", padx=(8, 8), pady=(16, 8))

        # --- Esquerda: vídeos escolhidos ---
        quadro = tema.cartao(esquerda, "Vídeos para converter")
        quadro.pack(fill=tk.BOTH, expand=True)
        botoes = ctk.CTkFrame(quadro, fg_color="transparent")
        botoes.pack(fill=tk.X, padx=16, pady=(10, 0))
        tema.botao(botoes, "+ Vídeos do PC…", tema.AZUL, self.escolher_do_pc, altura=34).pack(side=tk.LEFT)
        tema.botao(botoes, "+ Cortes já gerados…", tema.CINZA, self.escolher_cortes, altura=34).pack(
            side=tk.LEFT, padx=(8, 0))
        self.resumo = tema.rotulo(botoes, "", 12, suave=True)
        self.resumo.pack(side=tk.LEFT, padx=10)
        rolagem = ctk.CTkScrollableFrame(quadro, fg_color="transparent")
        rolagem.pack(fill=tk.BOTH, expand=True, padx=10, pady=(8, 6))
        self.lista = ListaArquivos(rolagem, "Nenhum vídeo ainda. Use os botões acima para escolher.",
                                   self.atualizar_resumo)
        self.lista.pack(fill=tk.X)
        tema.rotulo(quadro, "Cada vídeo vira um arquivo novo em Cortes/Convertidos. O original não é alterado.", 11,
                    suave=True).pack(anchor="w", padx=16, pady=(0, 12))

        # --- Direita: opções (as mesmas do editor: formato, WhatsApp, volume, placa, paralelos) ---
        self.painel = PainelSaida(direita)
        self.painel.pack(fill=tk.X)
        self.painel.formato_menu.set("Vertical 9:16 · fundo desfocado")  # o motivo mais comum de converter

        # --- Embaixo: converter e andamento ---
        embaixo = ctk.CTkFrame(j, fg_color="transparent")
        embaixo.grid(row=1, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 14))
        embaixo.columnconfigure(0, weight=1)
        self.btn = tema.botao(embaixo, "CONVERTER", tema.AZUL, self.iniciar, altura=50)
        self.btn.grid(row=0, column=0, sticky="ew")
        self.label = tema.rotulo(embaixo, "", 12, suave=True)
        self.label.grid(row=1, column=0, pady=(8, 0))
        self.barra = tema.barra_progresso(embaixo)
        self.barra.grid(row=2, column=0, sticky="ew", pady=(6, 0))

    def na_tela(self, funcao, *args, **kwargs):
        agendar(self.janela, funcao, *args, **kwargs)

    # --- Escolher vídeos ---
    def atualizar_resumo(self):
        n = len(self.lista.arquivos)
        self.resumo.configure(text=f"{n} vídeo(s)" if n else "")

    def escolher_do_pc(self):
        caminhos = filedialog.askopenfilenames(
            parent=self.raiz, title="Escolha os vídeos para converter",
            initialdir=PASTA_VIDEOS if os.path.isdir(PASTA_VIDEOS) else PASTA_SCRIPT,
            filetypes=[("Vídeos", " ".join("*" + e for e in EXT_VIDEO)), ("Todos os arquivos", "*.*")])
        self.adicionar([os.path.normpath(c) for c in caminhos])

    def escolher_cortes(self):
        janela = SeletorCortes(self.raiz, self.adicionar)
        janela.janela.after(150, janela.janela.focus_force)

    def adicionar(self, caminhos):
        novos = [c for c in caminhos if c not in self.lista.arquivos]
        if novos:
            self.lista.adicionar(novos)

    # --- Botão Converter / Cancelar ---
    def modo_cancelar(self):
        self.cancelado.clear()
        self.btn.configure(text="✕  CANCELAR", fg_color=tema.VERMELHO[0], hover_color=tema.VERMELHO[1],
                           command=self.cancelar, state="normal")

    def modo_converter(self):
        self.btn.configure(text="CONVERTER", fg_color=tema.AZUL[0], hover_color=tema.AZUL[1], command=self.iniciar,
                           state="normal")

    def cancelar(self):
        """Os vídeos já convertidos continuam na pasta; ao converter de novo, só faltam os restantes"""
        self.cancelado.set()
        self.btn.configure(text="Cancelando…", state="disabled")
        for processo in list(self.processos.values()):
            encerrar_processo(processo)

    def convertendo(self):
        return any(p.poll() is None for p in list(self.processos.values()))

    def encerrar(self):
        """Chamado ao fechar o programa. Retorna False se o usuário desistiu de fechar."""
        if self.convertendo():
            if not messagebox.askyesno("Conversão em andamento", "Ainda há vídeos sendo convertidos. Fechar e cancelar?",
                                       parent=self.raiz):
                return False
            self.cancelar()
        return True

    # --- Conversão ---
    def iniciar(self):
        arquivos = list(self.lista.arquivos)
        if not arquivos:
            avisos.avisar(self.raiz, "Escolha pelo menos um vídeo para converter.", "aviso")
            return
        faltando = [os.path.basename(a) for a in arquivos if not os.path.exists(a)]
        if faltando:
            avisos.avisar(self.raiz, "Estes vídeos não existem mais:\n" + "\n".join(faltando), "aviso")
            return
        self.modo_cancelar()
        threading.Thread(target=self.converter, args=(arquivos, self.painel.opcoes()), daemon=True).start()

    def mostrar_andamento(self, texto, fracao):
        self.na_tela(self.barra.set, fracao)
        self.na_tela(self.label.configure, text=texto, text_color=tema.TEXTO)

    def terminar(self, texto=None, erro=False):
        if texto:
            self.na_tela(self.label.configure, text=texto, text_color=tema.VERMELHO_TEXTO if erro else tema.VERDE_TEXTO)
        self.na_tela(self.modo_converter)
        self.na_tela(self.barra.set, 0)

    def preparar(self, arquivos, opcoes):
        """Lê a duração de cada vídeo e dá um nome de saída único: [{origem, duracao, nome, caminho, assinatura}]"""
        sufixo = " (vertical)" if opcoes["formato"] else " (convertido)"
        tarefas, usados = [], set()
        for origem in arquivos:
            duracao = info_midia(origem)["duracao"]
            if duracao <= 0:
                raise RuntimeError(f"Não consegui ler este vídeo:\n{origem}")
            base = os.path.splitext(os.path.basename(origem))[0] + sufixo
            nome, n = base, 2  # dois vídeos com o mesmo nome (de pastas diferentes): numera o segundo
            while nome.lower() in usados:
                nome, n = f"{base} ({n})", n + 1
            usados.add(nome.lower())
            duracao = round(duracao, 2)
            tarefas.append({"origem": origem, "duracao": duracao, "nome": nome,
                            "caminho": os.path.join(PASTA_SAIDA, nome + ".mp4"),
                            "assinatura": lote.assinatura(origem, 0, duracao, opcoes)})
        return tarefas

    def com_plano_b(self, gerar, usar_gpu):
        try:
            gerar()
        except RuntimeError:
            if not usar_gpu or self.cancelado.is_set():
                raise
            gerar(usar_gpu=False)

    def converter(self, arquivos, opcoes):
        os.makedirs(PASTA_SAIDA, exist_ok=True)
        try:
            tarefas = self.preparar(arquivos, opcoes)
        except RuntimeError as erro:
            self.terminar("Erro ao ler os vídeos", erro=True)
            self.na_tela(avisos.avisar, self.raiz, str(erro).split("\n")[0], "erro", detalhes=str(erro))
            return
        if opcoes["formato"] and any(t["duracao"] > LIMITE_SHORTS for t in tarefas):
            self.na_tela(avisos.avisar, self.raiz, "Alguns vídeos passam de 3 minutos: o YouTube só põe nos Shorts "
                         "vídeos verticais de até 3 minutos.", "aviso", segundos=9)
        registro, retomar = lote.Manifesto(PASTA_SAIDA), self.painel.retomar.get()

        def trabalhar(i, t, ao_fracao):
            if retomar and registro.pronto(t["caminho"], t["assinatura"]):
                return False  # já foi convertido com estas mesmas opções
            registro.iniciar(t["caminho"])

            def registrar(processo):
                if processo is None:
                    self.processos.pop(i, None)
                else:
                    self.processos[i] = processo
            gerar = lambda **extra: cortes.gerar_corte(
                t["origem"], 0, t["duracao"], t["caminho"], ao_iniciar=registrar, ao_progresso=ao_fracao,
                **{**opcoes, **extra})
            try:
                self.com_plano_b(gerar, opcoes["usar_gpu"])
            except Exception:
                if self.cancelado.is_set():  # conversão pela metade: não deixa arquivo quebrado na pasta
                    try:
                        os.remove(t["caminho"])
                    except OSError:
                        pass
                raise
            registro.concluir(t["caminho"], t["assinatura"])
            self.na_tela(avisos.avisar, self.raiz, f"{t['nome']} pronto ✓", "sucesso", segundos=2.5)
            return True

        def andamento(prontos, total, geral, rodando):
            self.mostrar_andamento(f"Vídeos: {prontos} de {total} prontos ({rodando} em andamento) — "
                                   f"{geral * 100:.0f}%", geral)

        gerados, pulados, erros = lote.executar(tarefas, trabalhar, self.painel.paralelos(), andamento, self.cancelado)
        if self.cancelado.is_set():
            self.terminar(f"Cancelado — {gerados + pulados} de {len(tarefas)} prontos. Converta de novo para continuar.")
            self.na_tela(avisos.avisar, self.raiz, f"Cancelado: {gerados + pulados} de {len(tarefas)} vídeos prontos. "
                         "Clique em Converter de novo para continuar.", "info", segundos=8)
            return
        if erros:
            i, erro = erros[0]
            self.terminar(f"Erro em \"{tarefas[i]['nome']}\" — {gerados + pulados} pronto(s). "
                          "Converta de novo para continuar de onde parou.", erro=True)
            self.na_tela(avisos.avisar, self.raiz, f"Erro ao converter \"{tarefas[i]['nome']}\" "
                         f"({gerados + pulados} pronto(s)).", "erro", detalhes=str(erro))
            return
        extra = f" ({pulados} já estavam prontos)" if pulados else ""
        self.terminar(f"✓ {gerados + pulados} vídeo(s) em Cortes{os.sep}Convertidos{extra}")
        self.na_tela(avisos.avisar, self.raiz, f"{gerados} vídeo(s) convertido(s){extra}", "sucesso", segundos=6)
        self.na_tela(abrir_pasta, PASTA_SAIDA)
        self.na_tela(self.app.atualizar_biblioteca)
