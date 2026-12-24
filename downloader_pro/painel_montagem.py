"""Painel "Montagem": juntar vários cortes num vídeo só (da lista de tempos ou de cortes já gerados)."""
import os
import tkinter as tk

import customtkinter as ctk

from . import midia, tema
from .arquivos import nome_de_arquivo
from .juncao import TRANSICOES, duracao_da_montagem, eh_imagem
from .lista_arquivos import ListaArquivos
from .seletor import SeletorCortes
from .tempos import formatar_duracao

FONTES = {"Cortes da lista": "lista", "Cortes já gerados": "prontos"}
DICAS = {"lista": "A ordem é a da lista de cortes (use ▲ ▼). Os nomes dos cortes não são usados.",
         "prontos": "Usa os arquivos escolhidos acima, na ordem mostrada. A lista de cortes não é usada."}


class PainelMontagem(ctk.CTkFrame):
    def __init__(self, pai, vinhetas, ao_mudar=None, duracoes_da_lista=None, ao_so_vinheta=None):
        """vinhetas: o PainelVinhetas (abertura e encerramento que entram no começo e no fim do vídeo final);
        duracoes_da_lista(): durações (s) dos cortes da lista de tempos do editor (fonte "Cortes da lista")"""
        super().__init__(pai, fg_color=tema.CARTAO, corner_radius=14, border_width=1, border_color=tema.BORDA)
        self.vinhetas = vinhetas
        self.ao_mudar = ao_mudar  # chamado quando a opção de juntar é ligada/desligada
        self.duracoes_da_lista = duracoes_da_lista or (lambda: [])
        self.fonte = tk.StringVar(value="lista")
        tema.rotulo(self, "MONTAGEM", 11, True, suave=True).pack(anchor="w", padx=16, pady=(12, 0))
        self.juntar = tk.BooleanVar(value=False)
        tema.chave(self, "Juntar os cortes num vídeo só", self.juntar, self.atualizar).pack(
            anchor="w", padx=16, pady=(8, 0))

        self.seletor = ctk.CTkSegmentedButton(
            self, values=list(FONTES), command=self.escolheu_fonte, height=32, corner_radius=8,
            fg_color=tema.CAMPO, selected_color=tema.AZUL[0], selected_hover_color=tema.AZUL[1],
            unselected_color=tema.CAMPO, unselected_hover_color=tema.CINZA[0], font=tema.fonte(12, True))
        self.seletor.set("Cortes da lista")
        self.seletor.pack(fill=tk.X, padx=16, pady=(8, 0))

        # Só aparece na fonte "Cortes já gerados"
        self.quadro_prontos = ctk.CTkFrame(self, fg_color="transparent")
        topo = ctk.CTkFrame(self.quadro_prontos, fg_color="transparent")
        topo.pack(fill=tk.X)
        tema.botao(topo, "+ Escolher cortes…", tema.CINZA, self.escolher, altura=32).pack(side=tk.LEFT)
        self.resumo = tema.rotulo(topo, "", 12, suave=True)
        self.resumo.pack(side=tk.LEFT, padx=10)
        # Sem rolagem própria (a coluna do editor já rola): a lista cresce conforme os cortes escolhidos
        self.lista = ListaArquivos(self.quadro_prontos, "Clique em \"+ Escolher cortes…\" para começar.",
                                   self.atualizar_resumo)
        self.lista.pack(fill=tk.X, pady=(6, 0))
        self.atualizar_resumo()

        self.detalhes = ctk.CTkFrame(self, fg_color="transparent")
        self.detalhes.pack(fill=tk.X, padx=16, pady=(10, 0))
        tema.rotulo(self.detalhes, "Nome", 12, suave=True).grid(row=0, column=0, sticky="w")
        self.nome = tema.campo(self.detalhes)
        self.nome.insert(0, "Vídeo montado")
        self.nome.grid(row=1, column=0, sticky="ew", padx=(0, 10))
        tema.rotulo(self.detalhes, "Transição", 12, suave=True).grid(row=0, column=1, sticky="w")
        self.transicao = tema.menu(self.detalhes, list(TRANSICOES), largura=170)
        self.transicao.set("Fade suave (0,5 s)")
        self.transicao.grid(row=1, column=1, sticky="e")
        self.detalhes.columnconfigure(0, weight=1)

        self.dica = tema.rotulo(self, DICAS["lista"], 11, suave=True, wraplength=300, justify="left")
        self.dica.pack(anchor="w", padx=16, pady=(6, 12))
        self.total_label = tema.rotulo(self, "", 13, True)  # "Montagem: 9 min 23 s", só com a montagem ligada
        self.total_visivel = False
        if ao_so_vinheta:  # cortes que já existem ganham a abertura/encerramento, um arquivo para cada um
            tema.botao(self, "Só colocar a vinheta em cortes prontos…", tema.CINZA, ao_so_vinheta, altura=32).pack(
                fill=tk.X, padx=16, pady=(4, 12))
        self.atualizar()

    def estado(self):
        return {"juntar": self.juntar.get(), "fonte": self.fonte.get(), "arquivos": list(self.lista.arquivos),
                "nome": self.nome.get(), "transicao": self.transicao.get()}

    def restaurar(self, dados):
        self.juntar.set(dados.get("juntar", False))
        fonte = dados.get("fonte", "lista")
        rotulo = next((r for r, v in FONTES.items() if v == fonte), "Cortes da lista")
        self.seletor.set(rotulo)
        self.fonte.set(FONTES[rotulo])
        self.lista.adicionar([a for a in dados.get("arquivos", []) if os.path.exists(a)])
        self.nome.configure(state="normal")
        self.nome.delete(0, tk.END)
        self.nome.insert(0, dados.get("nome", "Vídeo montado"))
        if dados.get("transicao") in TRANSICOES:
            self.transicao.set(dados["transicao"])
        self.atualizar()

    # --- Fonte dos cortes ---
    def escolheu_fonte(self, nome):
        self.fonte.set(FONTES[nome])
        self.atualizar()

    def escolher(self):
        janela = SeletorCortes(self.winfo_toplevel(), self.adicionar)
        janela.janela.after(150, janela.janela.focus_force)

    def adicionar(self, caminhos):
        self.lista.adicionar(caminhos)

    def atualizar_resumo(self):
        n = len(self.lista.arquivos)
        self.resumo.configure(text=f"{n} corte(s) escolhido(s)" if n else "nenhum corte escolhido")
        self.atualizar_total()

    # --- Duração total ---
    def duracao_de_vinheta(self, caminho):
        # vídeo: lê o arquivo na primeira vez (fica guardado); imagem: o tempo configurado
        return self.vinhetas.segundos_da_imagem() if eh_imagem(caminho) else midia.duracao_arquivo(caminho)

    def duracao_total(self):
        """None se a montagem está desligada; senão (segundos, quantidade de trechos).
        Os segundos são None enquanto as durações dos arquivos ainda estão sendo lidas."""
        if not self.juntar.get():
            return None
        if self.fonte.get() == "prontos":
            duracoes = self.lista.duracoes()
            if any(d is None for d in duracoes):
                return None, len(duracoes)
        else:
            duracoes = list(self.duracoes_da_lista())
        abertura, encerramento = self.vinhetas.abertura.caminho(), self.vinhetas.encerramento.caminho()
        if abertura:
            duracoes.insert(0, self.duracao_de_vinheta(abertura))
        if encerramento:
            duracoes.append(self.duracao_de_vinheta(encerramento))
        duracoes = [d for d in duracoes if d > 0]
        if not duracoes:
            return 0.0, 0
        return duracao_da_montagem(duracoes, TRANSICOES[self.transicao.get()]), len(duracoes)

    def atualizar_total(self):
        """Mostra (ou esconde) o total da montagem; chamado quando algo muda e de tempos em tempos"""
        if not hasattr(self, "total_visivel"):
            return  # o painel ainda está sendo montado
        total = self.duracao_total()
        if total is None:
            if self.total_visivel:
                self.total_label.pack_forget()
                self.total_visivel = False
            return
        segundos, n = total
        if segundos is None:
            texto = "Montagem: lendo as durações…"
        elif n == 0:
            texto = "Montagem: nenhum corte ainda"
        else:
            texto = f"Montagem: {formatar_duracao(segundos)}  ·  {n} trecho(s)"
        self.total_label.configure(text=texto)
        if not self.total_visivel:
            self.total_label.pack(anchor="w", padx=16, pady=(8, 0), before=self.dica)
            self.total_visivel = True

    def atualizar(self):
        ligado = self.juntar.get()
        estado = "normal" if ligado else "disabled"
        self.seletor.configure(state=estado)
        self.nome.configure(state=estado)
        self.transicao.configure(state=estado)
        fonte = self.fonte.get()
        if fonte == "prontos":
            self.quadro_prontos.pack(fill=tk.X, padx=16, pady=(8, 0), before=self.detalhes)
            self.lista.redesenhar()
        else:
            self.quadro_prontos.pack_forget()
        self.dica.configure(text=DICAS[fonte])
        self.atualizar_total()
        if self.ao_mudar:
            self.ao_mudar(ligado)

    def opcoes(self):
        """None se for para gerar cortes separados; senão
        {'nome', 'transicao' (segundos), 'fonte' ('lista' ou 'prontos'), 'arquivos' (se fonte 'prontos'),
        'abertura' e 'encerramento' (arquivo ou None), 'duracao_imagem' (segundos)}"""
        if not self.juntar.get():
            return None
        return {"nome": nome_de_arquivo(self.nome.get()) or "Vídeo montado",
                "transicao": TRANSICOES[self.transicao.get()], "fonte": self.fonte.get(),
                "arquivos": list(self.lista.arquivos), "abertura": self.vinhetas.abertura.caminho(),
                "encerramento": self.vinhetas.encerramento.caminho(), "duracao_imagem": self.vinhetas.segundos_da_imagem()}
