"""Página "Editar": escolher o vídeo, marcar cortes (player), definir o áudio e gerar."""
import json
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import avisos, cortes, projeto, tema
from .config import EXT_VIDEO, PASTA_CORTES, PASTA_SCRIPT, PASTA_VIDEOS, PASTA_VINHETAS
from .formatos import LIMITE_SHORTS
from .geracao import GeracaoEditor
from .janela_automatico import JanelaAutomatico
from .lista_cortes import ListaCortes
from .painel_audio import PainelAudio
from .painel_montagem import PainelMontagem
from .painel_saida import PainelSaida
from .painel_vinhetas import PainelVinhetas
from .player import PlayerCortes, carregar_vlc
from .sistema import agendar, encerrar_processo


class JanelaEditor(GeracaoEditor):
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
