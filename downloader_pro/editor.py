"""Página "Editar": escolher o vídeo, marcar cortes (player), definir o áudio e gerar."""
import json
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import avisos, cortes, juncao, lote, projeto, tema, trilha
from .arquivos import abrir_pasta, nome_livre
from .config import EXT_VIDEO, PASTA_CORTES, PASTA_SCRIPT, PASTA_VIDEOS, PASTA_VINHETAS
from .janela_automatico import JanelaAutomatico
from .formatos import LIMITE_SHORTS
from .lista_cortes import ListaCortes
from .painel_audio import PainelAudio
from .painel_montagem import PainelMontagem
from .painel_saida import PainelSaida
from .painel_vinhetas import PainelVinhetas
from .player import PlayerCortes, carregar_vlc
from .seletor import SeletorCortes
from .sistema import agendar, encerrar_processo
from .tempos import formatar_tempo

TRANSICAO_NO_CORTE = 0.5  # segundos de fade entre a vinheta e o corte, quando cada corte ganha a logo


class JanelaEditor:
    def __init__(self, pai, ao_iniciar_processo, video=None, ao_escolher_video=None):
        """pai: área de conteúdo da janela principal (a página é um quadro dentro dela).
        ao_iniciar_processo(processo): avisa a janela principal do ffmpeg em andamento (para encerrar ao fechar).
        ao_escolher_video(nome): avisa quando o vídeo muda (o menu lateral mostra o nome)."""
        self.ao_iniciar_processo = ao_iniciar_processo
        self.ao_escolher_video = ao_escolher_video
        self.video_atual = None
        self.player = None
        self.automatico = None
        self.vinhetas_lidas = None  # data da pasta Vinhetas/ na última leitura
        self.cancelado = threading.Event()  # o usuário clicou em Cancelar
        self.texto_gerar = "GERAR CORTES"
        self.projeto_pronto = False  # só salva o projeto depois de restaurar o anterior (senão apagaria ele)
        self.projeto_salvo = None  # texto do último estado gravado
        self.processos_corte = {}  # ffmpeg em andamento (vários, quando os cortes saem em paralelo)

        self.janela = ctk.CTkFrame(pai, fg_color="transparent")
        self.raiz = pai.winfo_toplevel()  # janelas (player, automático) e avisos pertencem à janela principal
        self.criar_widgets()
        if video:
            self.selecionar_video(video)
        # A detecção testa o ffmpeg de verdade; roda em segundo plano para a janela abrir sem demora
        threading.Thread(target=self.detectar_placa, daemon=True).start()
        self.atualizar_totais()

    def criar_widgets(self):
        j = self.janela
        j.columnconfigure(0, weight=3)
        j.columnconfigure(1, weight=2)
        j.rowconfigure(0, weight=1)
        esquerda = ctk.CTkFrame(j, fg_color="transparent")
        esquerda.grid(row=0, column=0, sticky="nsew", padx=(16, 8), pady=(16, 8))
        # Coluna rolável: com a montagem de cortes prontos aberta, ela passa da altura da janela
        direita = ctk.CTkScrollableFrame(j, fg_color="transparent")
        direita.grid(row=0, column=1, sticky="nsew", padx=(8, 8), pady=(16, 8))

        # --- Esquerda: vídeo e cortes ---
        quadro_video = tema.cartao(esquerda, "Vídeo")
        quadro_video.pack(fill=tk.X)
        self.video_label = tema.rotulo(quadro_video, "Nenhum vídeo selecionado", 13, True, suave=True,
                                       wraplength=520, justify="left", anchor="w")
        self.video_label.pack(fill=tk.X, padx=16, pady=(6, 0))
        botoes = ctk.CTkFrame(quadro_video, fg_color="transparent")
        botoes.pack(fill=tk.X, padx=16, pady=(10, 14))
        self.btn_assistir = tema.botao(botoes, "▶  Assistir e marcar cortes", tema.AZUL, self.abrir_player,
                                       state="disabled")
        self.btn_assistir.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tema.botao(botoes, "Escolher vídeo do PC…", tema.CINZA, self.escolher_video).pack(side=tk.LEFT, padx=(8, 0))

        quadro_cortes = tema.cartao(esquerda, "Cortes")
        quadro_cortes.pack(fill=tk.BOTH, expand=True, pady=(12, 0))
        self.lista = ListaCortes(quadro_cortes, nomes_existentes=self.nomes_gravados, altura=300,
                                 ao_automatico=self.abrir_automatico)
        self.lista.pack(fill=tk.BOTH, expand=True, padx=10, pady=(6, 12))

        # --- Direita: saída, montagem e áudio ---
        self.painel_saida = PainelSaida(direita)
        self.painel_saida.pack(fill=tk.X)

        embaixo = ctk.CTkFrame(self.janela, fg_color="transparent")
        self.btn_corte = tema.botao(embaixo, "GERAR CORTES", tema.AZUL, self.start_corte_thread, altura=50)
        self.painel_vinhetas = PainelVinhetas(direita)
        self.painel_vinhetas.pack(fill=tk.X, pady=(12, 0))
        self.painel_montagem = PainelMontagem(
            direita, self.painel_vinhetas, ao_mudar=self.mudou_montagem,
            duracoes_da_lista=self.duracoes_da_lista, ao_so_vinheta=self.so_vinheta)
        self.painel_montagem.pack(fill=tk.X, pady=(12, 0))
        self.painel_audio = PainelAudio(direita)
        self.painel_audio.pack(fill=tk.X, pady=(12, 0))

        # --- Embaixo: gerar e andamento ---
        embaixo.grid(row=1, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 14))
        self.btn_corte.grid(row=0, column=0, sticky="ew")
        embaixo.columnconfigure(0, weight=1)
        self.corte_label = tema.rotulo(embaixo, "", 12, suave=True)
        self.corte_label.grid(row=1, column=0, pady=(8, 0))
        self.corte_bar = tema.barra_progresso(embaixo)
        self.corte_bar.grid(row=2, column=0, sticky="ew", pady=(6, 0))

    def na_tela(self, funcao, *args, **kwargs):
        agendar(self.janela, funcao, *args, **kwargs)

    # --- Botão Gerar / Cancelar ---
    def mudou_montagem(self, juntar):
        self.texto_gerar = "GERAR VÍDEO MONTADO" if juntar else "GERAR CORTES"
        if self.btn_corte.cget("command") == self.start_corte_thread:  # não mexe no botão enquanto está gerando
            self.btn_corte.configure(text=self.texto_gerar)

    def modo_cancelar(self):
        """Enquanto gera, o botão vira Cancelar"""
        self.cancelado.clear()
        self.btn_corte.configure(text="✕  CANCELAR", fg_color=tema.VERMELHO[0], hover_color=tema.VERMELHO[1],
                                 command=self.cancelar, state="normal")

    def modo_gerar(self):
        self.btn_corte.configure(text=self.texto_gerar, fg_color=tema.AZUL[0], hover_color=tema.AZUL[1],
                                 command=self.start_corte_thread, state="normal")

    def cancelar(self):
        """Para a geração: os cortes que já ficaram prontos continuam lá, e dá para retomar depois"""
        self.cancelado.set()
        self.btn_corte.configure(text="Cancelando…", state="disabled")
        for processo in list(self.processos_corte.values()):
            encerrar_processo(processo)

    # --- Durações na tela ---
    def duracoes_da_lista(self):
        """Duração (s) de cada corte válido da lista de tempos"""
        return [fim - inicio for inicio, fim, _ in self.lista.ler_cortes()[0]]

    def duracao_alvo(self):
        """('Montagem' ou 'Maior corte', segundos) que a trilha de música precisa cobrir, ou None"""
        montagem = self.painel_montagem.duracao_total()
        if montagem is not None:
            return ("Montagem", montagem[0]) if montagem[0] else None
        duracoes = self.duracoes_da_lista()
        return ("Maior corte", max(duracoes)) if duracoes else None

    def atualizar_totais(self):
        """Atualiza o total da montagem e o resumo da trilha; repete a cada segundo enquanto a janela existe"""
        try:
            if not self.janela.winfo_exists():
                return
            if not self.janela.winfo_ismapped():  # página escondida: nada a atualizar
                self.janela.after(1000, self.atualizar_totais)
                return
            self.painel_montagem.atualizar_total()
            self.painel_audio.atualizar_trilha(self.duracao_alvo())
            self.salvar_projeto()
            # Vinhetas colocadas na pasta depois de abrir o editor aparecem nos menus (só relê se a pasta mudou)
            try:
                mudou = os.path.getmtime(PASTA_VINHETAS)
            except OSError:
                mudou = None
            if mudou != self.vinhetas_lidas:
                self.vinhetas_lidas = mudou
                self.painel_vinhetas.atualizar()
            self.janela.after(1000, self.atualizar_totais)
        except tk.TclError:
            pass

    def detectar_placa(self):
        if not cortes.placa_amd_disponivel():
            self.na_tela(self.painel_saida.sem_placa)

    # --- Vídeo e player ---
    def selecionar_video(self, caminho):
        self.video_atual = caminho
        self.video_label.configure(text=os.path.basename(caminho), text_color=tema.TEXTO)
        self.btn_assistir.configure(state="normal")
        if self.ao_escolher_video:
            self.ao_escolher_video(os.path.splitext(os.path.basename(caminho))[0])

    def escolher_video(self):
        caminho = filedialog.askopenfilename(
            parent=self.janela, title="Escolha o vídeo para cortar",
            initialdir=PASTA_VIDEOS if os.path.isdir(PASTA_VIDEOS) else PASTA_SCRIPT,
            filetypes=[("Vídeos", " ".join("*" + e for e in EXT_VIDEO)), ("Todos os arquivos", "*.*")])
        if caminho:
            self.selecionar_video(os.path.normpath(caminho))

    def abrir_automatico(self):
        """Abre a janela que cria vários cortes de uma vez (partes iguais ou momentos fortes)"""
        if not self.video_atual:
            avisos.avisar(self.raiz, "Escolha um vídeo primeiro para criar os cortes automáticos.", "aviso")
            return
        if self.automatico and self.automatico.janela.winfo_exists():
            self.automatico.janela.focus_force()
            return
        self.automatico = JanelaAutomatico(self.raiz, self.video_atual, self.lista)

    def abrir_player(self):
        vlc = carregar_vlc()
        if vlc is None:
            avisos.avisar(self.raiz, "VLC não encontrado: instale o VLC de 64 bits para usar o player.", "erro",
                          detalhes="Para assistir e marcar os cortes, instale o VLC de 64 bits:\n\n"
                                   "winget install VideoLAN.VLC\n\nou baixe em videolan.org")
            return
        if self.player and self.player.janela.winfo_exists():  # só um player por vez
            self.player.fechar()
        self.player = PlayerCortes(self.raiz, self.video_atual, vlc, self.lista)

    # --- Cortes ---
    def registrar_processo(self, chave, processo):
        """ao_iniciar do ffmpeg: recebe o processo ao começar e None ao terminar"""
        if processo is None:
            self.processos_corte.pop(chave, None)
        else:
            self.processos_corte[chave] = processo
            self.ao_iniciar_processo(processo)

    def pasta_da_aula(self, criar=True):
        pasta = os.path.join(PASTA_CORTES, os.path.splitext(os.path.basename(self.video_atual))[0])
        if criar:
            os.makedirs(pasta, exist_ok=True)
        return pasta

    def nomes_gravados(self):
        """Nomes (sem extensão) dos cortes já gravados desta aula, para o nome padrão não repetir"""
        if not self.video_atual:
            return []
        try:
            return [os.path.splitext(nome)[0] for nome in os.listdir(self.pasta_da_aula(criar=False))]
        except OSError:
            return []

    def start_corte_thread(self):
        try:
            audio = self.painel_audio.opcoes()
        except ValueError as e:
            avisos.avisar(self.raiz, str(e), "aviso")
            return
        opcoes = {**self.painel_saida.opcoes(), **audio}
        montagem = self.painel_montagem.opcoes()

        if montagem and montagem["fonte"] == "prontos":  # junta cortes que já existem (não usa o vídeo nem a lista)
            vinhetas = bool(montagem["abertura"]) + bool(montagem["encerramento"])
            if not montagem["arquivos"] or len(montagem["arquivos"]) + vinhetas < 2:
                avisos.avisar(self.raiz, "Escolha pelo menos 2 cortes para juntar (botão \"+ Escolher cortes…\"), "
                              "ou 1 corte com uma vinheta.", "aviso")
                return
            self.modo_cancelar()
            threading.Thread(target=self.montar_prontos, args=(opcoes, montagem), daemon=True).start()
            return

        if not self.video_atual:
            avisos.avisar(self.raiz, "Escolha um vídeo primeiro (ou use a montagem com cortes já gerados).", "aviso")
            return
        lista, erros = self.lista.ler_cortes()
        if opcoes["formato"] and any(fim - inicio > LIMITE_SHORTS for inicio, fim, _ in lista):
            avisos.avisar(self.raiz, "Alguns cortes passam de 3 minutos: o YouTube só põe nos Shorts vídeos "
                          "verticais de até 3 minutos.", "aviso", segundos=9)
        if erros:
            avisos.avisar(self.raiz, "Corrija os cortes:\n" + "\n".join(erros), "aviso", segundos=9)
            return
        if not lista:
            avisos.avisar(self.raiz, "Preencha pelo menos um corte (início e fim), ex: 15:05 e 16:20", "aviso")
            return
        if montagem and (len(lista) > 1 or montagem["abertura"] or montagem["encerramento"]):
            alvo, argumentos = self.fazer_montagem, (lista, opcoes, montagem)
        else:  # com um corte só, "juntar" não muda nada: sai como corte comum
            vinhetas = self.painel_vinhetas.opcoes()
            if not (vinhetas["em_cada_corte"] and (vinhetas["abertura"] or vinhetas["encerramento"])):
                vinhetas = None  # sem vinheta em cada corte: gera os cortes puros, como sempre
            alvo, argumentos = self.fazer_cortes, (lista, opcoes, vinhetas, self.painel_audio.continuar_entre_cortes())
        self.modo_cancelar()
        threading.Thread(target=alvo, args=argumentos, daemon=True).start()

    def com_plano_b(self, gerar, usar_gpu):
        """Roda gerar(); se a placa de vídeo falhar, refaz pelo processador (mais lento, mas funciona)"""
        try:
            gerar()
        except RuntimeError:
            if not usar_gpu or self.cancelado.is_set():
                raise
            gerar(usar_gpu=False)

    def mostrar_andamento(self, texto, fracao):
        self.na_tela(self.corte_bar.set, fracao)
        self.na_tela(self.corte_label.configure, text=texto, text_color=tema.TEXTO)

    def terminar(self, texto=None, erro=False):
        if texto:
            self.na_tela(self.corte_label.configure, text=texto,
                         text_color=tema.VERMELHO_TEXTO if erro else tema.VERDE_TEXTO)
        self.na_tela(self.modo_gerar)
        self.na_tela(self.corte_bar.set, 0)

    def executar_montagem(self, trechos, pasta, opcoes, montagem):
        """Junta os trechos [(arquivo, início, fim)] num vídeo só dentro de 'pasta'"""
        caminho = None
        try:
            if self.cancelado.is_set():
                raise RuntimeError("cancelado")
            caminho = nome_livre(pasta, montagem["nome"])  # não sobrescreve uma montagem anterior
            nome = os.path.basename(caminho)
            gerar = lambda **extra: juncao.juntar_cortes(
                trechos, caminho, montagem["transicao"], ao_iniciar=lambda p: self.registrar_processo("montagem", p),
                abertura=montagem["abertura"], encerramento=montagem["encerramento"],
                duracao_imagem=montagem["duracao_imagem"],
                ao_progresso=lambda f: self.mostrar_andamento(
                    f"Montando {nome} ({len(trechos)} cortes) — {f * 100:.0f}%", f),
                **{**opcoes, **extra})
            self.com_plano_b(gerar, opcoes["usar_gpu"])
            self.terminar(f"✓ {nome} gerado em Cortes\\{os.path.basename(pasta)}")
            self.na_tela(avisos.avisar, self.raiz, f"{nome} pronto ✓", "sucesso", segundos=6)
            self.na_tela(abrir_pasta, pasta)
        except Exception as e:
            if self.cancelado.is_set():
                if caminho and os.path.exists(caminho):
                    try:
                        os.remove(caminho)  # montagem pela metade
                    except OSError:
                        pass
                self.terminar("Montagem cancelada")
                self.na_tela(avisos.avisar, self.raiz, "Montagem cancelada", "info")
                return
            self.terminar("Erro ao montar o vídeo", erro=True)
            self.na_tela(avisos.avisar, self.raiz, "Não consegui montar o vídeo", "erro", detalhes=str(e))

    def fazer_montagem(self, lista, opcoes, montagem):
        """Junta os cortes da lista (tempos do vídeo atual), na ordem dela, num vídeo só"""
        trechos = [(self.video_atual, inicio, fim) for inicio, fim, _ in lista]
        self.executar_montagem(trechos, self.pasta_da_aula(), opcoes, montagem)

    def montar_prontos(self, opcoes, montagem):
        """Junta cortes que já foram gerados (arquivos), na ordem escolhida, num vídeo só"""
        pasta = os.path.join(PASTA_CORTES, "Montagens")
        os.makedirs(pasta, exist_ok=True)
        try:
            trechos = juncao.trechos_de_arquivos(montagem["arquivos"])
        except RuntimeError as e:
            self.na_tela(avisos.avisar, self.raiz, str(e).split("\n")[0], "erro", detalhes=str(e))
            self.terminar()
            return
        self.executar_montagem(trechos, pasta, opcoes, montagem)

    # --- Só a vinheta, em cortes que já existem ---
    def so_vinheta(self):
        """Escolhe cortes prontos e gera uma cópia de cada um com a abertura e o encerramento (os originais ficam)"""
        if self.btn_corte.cget("command") != self.start_corte_thread:
            avisos.avisar(self.raiz, "Espere a geração terminar (ou cancele) antes de colocar vinhetas.", "aviso")
            return
        vinhetas = self.painel_vinhetas.opcoes()
        if not (vinhetas["abertura"] or vinhetas["encerramento"]):
            avisos.avisar(self.raiz, "Escolha a abertura e/ou o encerramento no quadro \"Vinhetas (logo)\" primeiro.",
                          "aviso")
            return
        janela = SeletorCortes(self.raiz, self.colocar_vinhetas_em, "Escolher cortes para colocar a vinheta",
                               "Cada corte escolhido vira um arquivo novo, com a vinheta. Os originais não mudam.")
        janela.janela.after(150, janela.janela.focus_force)

    def colocar_vinhetas_em(self, caminhos):
        if not caminhos:
            return
        vinhetas = self.painel_vinhetas.opcoes()  # lê de novo: pode ter mudado enquanto a janela estava aberta
        opcoes = {**self.painel_saida.opcoes(), "formato": None}  # cortes prontos já têm o formato certo
        self.modo_cancelar()
        threading.Thread(target=self.colocar_vinhetas, args=(list(caminhos), vinhetas, opcoes), daemon=True).start()

    def colocar_vinhetas(self, caminhos, vinhetas, opcoes):
        pasta = os.path.join(PASTA_CORTES, "Com vinheta")
        os.makedirs(pasta, exist_ok=True)
        total, feitos, caminho = len(caminhos), 0, None
        try:
            for i, origem in enumerate(caminhos):
                if self.cancelado.is_set():
                    raise RuntimeError("cancelado")
                nome = os.path.splitext(os.path.basename(origem))[0]
                caminho = nome_livre(pasta, nome)
                trechos = juncao.trechos_de_arquivos([origem])
                andamento = lambda f, i=i, nome=nome: self.mostrar_andamento(
                    f"Vinheta {i + 1} de {total}: {nome} — {f * 100:.0f}%", (i + f) / total)
                gerar = lambda **extra: juncao.juntar_cortes(
                    trechos, caminho, TRANSICAO_NO_CORTE, ao_iniciar=lambda p: self.registrar_processo("vinheta", p),
                    abertura=vinhetas["abertura"], encerramento=vinhetas["encerramento"],
                    duracao_imagem=vinhetas["duracao_imagem"], ao_progresso=andamento, **{**opcoes, **extra})
                self.com_plano_b(gerar, opcoes["usar_gpu"])
                feitos += 1
                caminho = None
            self.terminar(f"✓ {feitos} corte(s) com vinheta em Cortes\\Com vinheta")
            self.na_tela(avisos.avisar, self.raiz, f"{feitos} corte(s) com vinheta ✓", "sucesso", segundos=6)
            self.na_tela(abrir_pasta, pasta)
        except Exception as e:
            if caminho and os.path.exists(caminho):
                try:
                    os.remove(caminho)  # arquivo pela metade
                except OSError:
                    pass
            if self.cancelado.is_set():
                self.terminar(f"Cancelado — {feitos} de {total} com vinheta")
                self.na_tela(avisos.avisar, self.raiz, f"Cancelado: {feitos} de {total} prontos", "info")
                return
            self.terminar(f"Erro — {feitos} de {total} com vinheta", erro=True)
            self.na_tela(avisos.avisar, self.raiz, "Não consegui colocar a vinheta", "erro", detalhes=str(e))

    @staticmethod
    def duracoes_de_saida(lista, vinhetas):
        """Duração (s) final de cada corte da lista: o trecho mais a abertura e o encerramento, se houver"""
        def duracao_vinheta(chave):
            if not (vinhetas and vinhetas[chave]):
                return []
            _, inicio, fim = juncao.trecho_de_vinheta(vinhetas[chave], vinhetas["duracao_imagem"])
            return [fim - inicio]
        antes, depois = duracao_vinheta("abertura"), duracao_vinheta("encerramento")
        return [juncao.duracao_da_montagem(antes + [fim - inicio] + depois, TRANSICAO_NO_CORTE)
                for inicio, fim, _ in lista]

    def fazer_cortes(self, lista, opcoes, vinhetas=None, continuar_playlist=False):
        """Gera um arquivo para cada corte da lista, vários ao mesmo tempo, pulando os que já estão prontos.
        Com 'vinhetas' (dict do PainelVinhetas), cada corte ganha a abertura no começo e o encerramento no fim."""
        video, pasta = self.video_atual, self.pasta_da_aula()
        registro, retomar = lote.Manifesto(pasta), self.painel_saida.retomar.get()
        fatias = [(None, 0)] * len(lista)
        if continuar_playlist:  # cada corte pega o pedaço seguinte da playlist
            try:
                fatias = trilha.fatias_por_corte(opcoes["musica"], self.duracoes_de_saida(lista, vinhetas),
                                                 opcoes.get("inicio_musica", 0))
            except RuntimeError as erro:
                self.terminar("Erro na playlist de músicas", erro=True)
                self.na_tela(avisos.avisar, self.raiz, str(erro).split("\n")[0], "erro", detalhes=str(erro))
                return
        tarefas, usados = [], set()
        for (inicio, fim, nome), (musicas, comeco) in zip(lista, fatias):
            nome = nome or f"corte {formatar_tempo(inicio)} a {formatar_tempo(fim)}"
            final, n = nome, 2  # dois cortes com o mesmo nome na lista: numera o segundo
            while final.lower() in usados:
                final, n = f"{nome} ({n})", n + 1
            usados.add(final.lower())
            do_corte = {**opcoes, "musica": musicas, "inicio_musica": comeco} if musicas else opcoes
            tarefas.append({"inicio": inicio, "fim": fim, "nome": final, "caminho": os.path.join(pasta, final + ".mp4"),
                            "opcoes": do_corte, "assinatura": lote.assinatura(video, inicio, fim, do_corte, vinhetas)})

        def trabalhar(i, t, ao_fracao):
            if retomar and registro.pronto(t["caminho"], t["assinatura"]):
                return False  # já foi gerado com estas mesmas opções
            registro.iniciar(t["caminho"])
            iniciar = lambda p: self.registrar_processo(i, p)
            if vinhetas:
                gerar = lambda **extra: juncao.juntar_cortes(
                    [(video, t["inicio"], t["fim"])], t["caminho"], TRANSICAO_NO_CORTE, ao_iniciar=iniciar,
                    abertura=vinhetas["abertura"], encerramento=vinhetas["encerramento"],
                    duracao_imagem=vinhetas["duracao_imagem"], ao_progresso=ao_fracao, **{**t["opcoes"], **extra})
            else:
                gerar = lambda **extra: cortes.gerar_corte(
                    video, t["inicio"], t["fim"], t["caminho"], ao_iniciar=iniciar, ao_progresso=ao_fracao,
                    **{**t["opcoes"], **extra})
            try:
                self.com_plano_b(gerar, opcoes["usar_gpu"])
            except Exception:
                if self.cancelado.is_set():  # corte pela metade: não deixa arquivo quebrado na pasta
                    try:
                        os.remove(t["caminho"])
                    except OSError:
                        pass
                raise
            registro.concluir(t["caminho"], t["assinatura"])
            self.na_tela(avisos.avisar, self.raiz, f"{t['nome']} pronto ✓", "sucesso", segundos=2.5)
            return True

        def andamento(prontos, total, geral, rodando):
            self.mostrar_andamento(f"Cortes: {prontos} de {total} prontos ({rodando} em andamento) — "
                                   f"{geral * 100:.0f}%", geral)

        gerados, pulados, erros = lote.executar(
            tarefas, trabalhar, self.painel_saida.paralelos(), andamento, self.cancelado)
        if self.cancelado.is_set():
            self.terminar(f"Cancelado — {gerados + pulados} de {len(tarefas)} prontos. Gere de novo para continuar de onde parou.")
            self.na_tela(avisos.avisar, self.raiz, f"Cancelado: {gerados + pulados} de {len(tarefas)} cortes prontos. "
                         "Clique em Gerar de novo para continuar.", "info", segundos=8)
            return
        local = "Cortes" + os.sep + os.path.basename(pasta)
        if erros:
            i, erro = erros[0]
            self.terminar(f"Erro no corte \"{tarefas[i]['nome']}\" — {gerados + pulados} pronto(s). "
                          "Gere de novo para continuar de onde parou.", erro=True)
            self.na_tela(avisos.avisar, self.raiz, f"Erro no corte \"{tarefas[i]['nome']}\" ({gerados + pulados} "
                         "pronto(s)). Clique em Gerar de novo para continuar.", "erro", detalhes=str(erro))
            return
        extra = f" ({pulados} já estavam prontos)" if pulados else ""
        self.terminar(f"✓ {gerados + pulados} corte(s) em {local}{extra}")
        self.na_tela(avisos.avisar, self.raiz, f"{gerados} corte(s) gerado(s){extra}", "sucesso", segundos=6)
        self.na_tela(abrir_pasta, pasta)

    # --- Projeto salvo ---
    def estado(self):
        return {"video": self.video_atual, "cortes": self.lista.estado(), "audio": self.painel_audio.estado(),
                "vinhetas": self.painel_vinhetas.estado(), "saida": self.painel_saida.estado(),
                "montagem": self.painel_montagem.estado()}

    def salvar_projeto(self):
        """Grava o projeto se algo mudou desde a última vez (chamado a cada segundo e ao fechar o programa)"""
        if not self.projeto_pronto or self.lista.pendentes:  # lista ainda sendo montada: o estado está incompleto
            return
        estado = self.estado()
        texto = json.dumps(estado, sort_keys=True, ensure_ascii=False)
        if texto != self.projeto_salvo and projeto.salvar(estado):
            self.projeto_salvo = texto

    def iniciar_projeto(self, dados, com_cortes=True):
        """Restaura o projeto salvo (dados) e só então liga o salvamento automático. Sem cortes (com_cortes=False),
        recoloca só as opções: serve quando outro vídeo foi aberto e os tempos salvos seriam de outro vídeo."""
        restaurados = 0
        if dados:
            try:
                self.painel_audio.restaurar(dados.get("audio", {}))
                self.painel_vinhetas.restaurar(dados.get("vinhetas", {}))
                self.painel_saida.restaurar(dados.get("saida", {}))
                self.painel_montagem.restaurar(dados.get("montagem", {}))
                if com_cortes:
                    if dados.get("video") and os.path.exists(dados["video"]):
                        self.selecionar_video(dados["video"])
                    if dados.get("cortes"):
                        self.lista.restaurar(dados["cortes"])
                        restaurados = len(dados["cortes"])
            except Exception as erro:  # um projeto estranho não pode impedir o editor de abrir
                avisos.avisar(self.raiz, "Não consegui restaurar tudo do projeto anterior.", "aviso", detalhes=str(erro))
        self.projeto_pronto = True
        if restaurados:
            avisos.avisar(self.raiz, f"Projeto anterior restaurado: {restaurados} corte(s) e as opções.", "info", segundos=6)

    def gerando(self):
        return any(p.poll() is None for p in list(self.processos_corte.values()))

    def encerrar(self):
        """Chamado ao fechar o programa: confirma se há cortes sendo gerados e fecha o player e os cortes
        automáticos. Retorna False se o usuário desistiu de fechar."""
        self.salvar_projeto()
        if self.gerando():
            if not messagebox.askyesno("Cortes em andamento",
                                       "Ainda há cortes sendo gerados. Fechar e cancelar?", parent=self.raiz):
                return False
            for processo in list(self.processos_corte.values()):
                encerrar_processo(processo)
        if self.player and self.player.janela.winfo_exists():
            self.player.fechar()
        if self.automatico and self.automatico.janela.winfo_exists():
            self.automatico.fechar()
        return True
