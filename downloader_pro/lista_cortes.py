"""Tabela de cortes: uma linha por corte (início, fim e nome), com ordem ajustável."""
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from . import avisos, tema
from .arquivos import nome_de_arquivo
from .tempos import formatar_tempo, para_segundos, tempo_curto


TEXTO_DICA = "Tempos em minutos:segundos (ex: 15:05)  •  Enter no nome cria outro corte"
LOTE = 3  # linhas criadas por vez em adicionar_cortes: a janela continua respondendo entre um lote e outro


class ListaCortes(ctk.CTkFrame):
    def __init__(self, pai, nomes_existentes=None, altura=250, ao_automatico=None):
        """nomes_existentes(): nomes já usados por cortes gravados (para o nome padrão não repetir);
        ao_automatico(): se dado, aparece o botão "Cortes automáticos" que chama essa função"""
        super().__init__(pai, fg_color="transparent")
        self.nomes_existentes = nomes_existentes or (lambda: [])
        self.linhas = []

        cabecalho = ctk.CTkFrame(self, fg_color="transparent")
        cabecalho.pack(fill=tk.X, padx=(6, 22))
        for texto, largura in (("INÍCIO", 74), ("FIM", 74), ("NOME DO CORTE", 0)):
            tema.rotulo(cabecalho, texto, 10, True, suave=True, width=largura, anchor="w").pack(
                side=tk.LEFT, padx=(0, 6), fill=tk.X, expand=not largura)

        # Botão e dica primeiro (embaixo): a lista ocupa o que sobrar e nunca esconde o botão
        self.dica = tema.rotulo(self, TEXTO_DICA, 11, suave=True)
        self.dica.pack(side=tk.BOTTOM, anchor="w", padx=6, pady=(6, 0))
        self.pendentes = 0  # linhas que ainda estão sendo criadas em lote (adicionar_cortes)
        botoes = ctk.CTkFrame(self, fg_color="transparent")
        botoes.pack(side=tk.BOTTOM, anchor="w", padx=6, pady=(6, 0))
        tema.botao(botoes, "+ Adicionar corte", tema.CINZA, self.adicionar_linha, altura=34).pack(side=tk.LEFT)
        if ao_automatico:
            tema.botao(botoes, "✨ Cortes automáticos…", tema.ROXO, ao_automatico, altura=34).pack(
                side=tk.LEFT, padx=(8, 0))
        tema.botao(botoes, "🗑 Limpar todos", tema.VERMELHO, self.limpar_com_confirmacao, altura=34).pack(
            side=tk.LEFT, padx=(8, 0))
        self.quadro = ctk.CTkScrollableFrame(self, fg_color="transparent", height=altura)
        self.quadro.pack(fill=tk.BOTH, expand=True)
        self.adicionar_linha()

    # --- Nome padrão ---
    def nome_padrao(self):
        """'Corte 1', 'Corte 2'...: o primeiro número que ainda não está na lista nem nos cortes já gravados"""
        usados = {l["nome"].get().strip().lower() for l in self.linhas}
        usados |= {nome.lower() for nome in self.nomes_existentes()}
        n = 1
        while f"corte {n}" in usados:
            n += 1
        return f"Corte {n}"

    @staticmethod
    def vazia(linha):
        """Linha sem tempos e com o nome ainda no padrão (ou sem nome): conta como linha em branco"""
        return (not linha["inicio"].get().strip() and not linha["fim"].get().strip()
                and linha["nome"].get().strip() in ("", linha["nome_padrao"]))

    # --- Linhas ---
    def rolar_ate_o_fim(self):
        self.after(60, lambda: self.quadro._parent_canvas.yview_moveto(1.0))

    def adicionar_linha(self, focar=True, rolar=True, nome=None):
        padrao = nome if nome is not None else self.nome_padrao()
        linha = ctk.CTkFrame(self.quadro, fg_color="transparent")
        linha.pack(fill=tk.X, pady=3)
        inicio = tema.campo(linha, width=74, justify="center", placeholder_text="00:00")
        fim = tema.campo(linha, width=74, justify="center", placeholder_text="00:00")
        nome = tema.campo(linha)
        nome.insert(0, padrao)
        inicio.pack(side=tk.LEFT, padx=(0, 6))
        fim.pack(side=tk.LEFT, padx=(0, 6))
        nome.pack(side=tk.LEFT, padx=(0, 4), fill=tk.X, expand=True)
        tema.botao_pequeno(linha, "▲", lambda: self.mover_linha(linha, -1), 28).pack(side=tk.LEFT)
        tema.botao_pequeno(linha, "▼", lambda: self.mover_linha(linha, 1), 28).pack(side=tk.LEFT)
        tema.botao_pequeno(linha, "✕", lambda: self.remover_linha(linha), 28, cor_texto=tema.VERMELHO_TEXTO).pack(
            side=tk.LEFT)
        nome.bind("<Return>", lambda e: self.adicionar_linha())

        self.linhas.append({"frame": linha, "inicio": inicio, "fim": fim, "nome": nome, "nome_padrao": padrao})
        if focar:
            inicio.focus_set()
        if rolar:
            self.rolar_ate_o_fim()
        return self.linhas[-1]

    def adicionar_corte(self, inicio, fim):
        """Coloca um corte marcado no player na lista (usa a primeira linha em branco, se houver)"""
        # focar=False: não tira o foco do player, senão os atalhos de teclado param de funcionar
        linha = next((l for l in self.linhas if self.vazia(l)), None) or self.adicionar_linha(focar=False)
        linha["inicio"].delete(0, tk.END)
        linha["fim"].delete(0, tk.END)
        linha["inicio"].insert(0, tempo_curto(inicio))
        linha["fim"].insert(0, tempo_curto(fim))
        self.rolar_ate_o_fim()

    def limpar(self):
        """Apaga todas as linhas e volta a uma linha em branco"""
        for linha in self.linhas:
            linha["frame"].destroy()
        self.linhas = []
        self.adicionar_linha(focar=False)

    def limpar_com_confirmacao(self):
        """Botão 'Limpar todos': apaga a lista inteira (pergunta antes se há mais de um corte preenchido)"""
        if self.pendentes > 0:
            avisos.avisar(self.winfo_toplevel(), "Espere: os cortes ainda estão sendo criados.", "aviso")
            return
        preenchidos = sum(1 for l in self.linhas if not self.vazia(l))
        if preenchidos == 0:
            return
        if preenchidos > 1 and not messagebox.askyesno(
                "Limpar todos os cortes", f"Apagar os {preenchidos} cortes da lista? Os vídeos já gerados não são "
                "afetados.", parent=self.winfo_toplevel()):
            return
        self.limpar()

    def adicionar_cortes(self, cortes, substituir=False, ao_terminar=None):
        """Cria várias linhas. cortes: [(início, fim, nome)] em segundos; 'substituir' apaga antes todos os
        cortes que já estão na lista.

        Cada linha tem vários componentes e criá-los leva ~0,1 s: com dezenas de linhas, fazer tudo de uma vez
        congelaria a janela. Por isso as linhas são criadas em lotes pequenos (a janela segue respondendo e o
        andamento aparece na dica de baixo). ao_terminar(quantidade) é chamado quando acabar.
        """
        if substituir:
            self.limpar()
        fila, total = list(cortes), len(cortes)
        vazias = [l for l in self.linhas if self.vazia(l)]  # procura as linhas em branco uma vez só
        self.pendentes = total

        def lote():
            if not self.winfo_exists():
                return
            for _ in range(LOTE):
                if not fila:
                    break
                inicio, fim, nome = fila.pop(0)
                if vazias:
                    linha = vazias.pop(0)
                    linha["nome"].delete(0, tk.END)
                    linha["nome"].insert(0, nome)
                else:  # a linha nova já nasce com o nome (sem recalcular o nome padrão a cada uma)
                    linha = self.adicionar_linha(focar=False, rolar=False, nome=nome)
                linha["inicio"].delete(0, tk.END)
                linha["fim"].delete(0, tk.END)
                linha["inicio"].insert(0, inicio if isinstance(inicio, str) else tempo_curto(inicio))
                linha["fim"].insert(0, fim if isinstance(fim, str) else tempo_curto(fim))
                self.pendentes -= 1
            if fila:
                self.dica.configure(text=f"Criando as linhas…  {total - len(fila)} de {total}", text_color=tema.AMARELO)
                self.after(1, lote)
            else:
                self.dica.configure(text=TEXTO_DICA, text_color=tema.SUAVE)
                self.quadro._parent_canvas.yview_moveto(0.0)  # mostra o começo da lista
                if ao_terminar:
                    ao_terminar(total)
        lote()

    def estado(self):
        """Linhas preenchidas, como estão escritas na tela: [{'inicio', 'fim', 'nome'}] (para salvar o projeto)"""
        return [{"inicio": l["inicio"].get(), "fim": l["fim"].get(), "nome": l["nome"].get()}
                for l in self.linhas if not self.vazia(l)]

    def restaurar(self, linhas):
        """Recoloca as linhas salvas por estado() (em lotes, como adicionar_cortes)"""
        self.adicionar_cortes([(l["inicio"], l["fim"], l["nome"]) for l in linhas], substituir=True)

    def nomes_na_lista(self):
        return {l["nome"].get().strip().lower() for l in self.linhas}

    def mover_linha(self, linha, direcao):
        """Sobe (-1) ou desce (+1) um corte na lista; a ordem da lista é a ordem do vídeo montado"""
        posicao = next(i for i, l in enumerate(self.linhas) if l["frame"] is linha)
        destino = posicao + direcao
        if not 0 <= destino < len(self.linhas):
            return
        self.linhas[posicao], self.linhas[destino] = self.linhas[destino], self.linhas[posicao]
        for l in self.linhas:  # reempilha as linhas na nova ordem
            l["frame"].pack_forget()
            l["frame"].pack(fill=tk.X, pady=3)

    def remover_linha(self, linha):
        if len(self.linhas) == 1:
            # Sempre fica pelo menos uma linha: volta ao estado em branco
            unica = self.linhas[0]
            for campo in ("inicio", "fim", "nome"):
                unica[campo].delete(0, tk.END)
            unica["nome"].insert(0, unica["nome_padrao"])
            return
        self.linhas = [l for l in self.linhas if l["frame"] is not linha]
        linha.destroy()

    def ler_cortes(self):
        """Lê os cortes da tela. Retorna ([(início, fim, nome)], [mensagens de erro])"""
        if self.pendentes > 0:  # ainda criando as linhas em lote: a lista está incompleta
            return [], ["As linhas ainda estão sendo criadas. Aguarde alguns segundos e tente de novo."]
        cortes, erros = [], []
        for n, linha in enumerate(self.linhas, start=1):
            if self.vazia(linha):
                continue
            nome = nome_de_arquivo(linha["nome"].get())
            try:
                inicio = para_segundos(linha["inicio"].get().strip())
                fim = para_segundos(linha["fim"].get().strip())
            except ValueError:
                erros.append(f"Corte {n}: preencha início e fim como minutos:segundos (ex: 15:05)")
                continue
            if fim <= inicio:
                erros.append(f"Corte {n}: o fim ({formatar_tempo(fim)}) precisa ser depois do início "
                             f"({formatar_tempo(inicio)})")
                continue
            cortes.append((inicio, fim, nome))
        return cortes, erros
